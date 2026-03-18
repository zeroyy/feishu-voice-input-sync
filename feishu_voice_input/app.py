from __future__ import annotations

import json
import logging
import os
import subprocess
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1


@dataclass
class AppConfig:
    feishu_app_id: str
    feishu_app_secret: str
    output_md_path: Path
    target_chat_id: Optional[str]
    log_level: str
    enable_auto_fill: bool
    auto_fill_max_chars: int
    auto_fill_rate_per_second: int
    auto_fill_rate_per_minute: int
    auto_fill_blacklist_apps: tuple[str, ...]

    @classmethod
    def load(cls) -> "AppConfig":
        load_dotenv()

        app_id = os.getenv("FEISHU_APP_ID", "").strip()
        app_secret = os.getenv("FEISHU_APP_SECRET", "").strip()
        output_md_path = Path(os.getenv("OUTPUT_MD_PATH", "./data/notes.md")).expanduser()
        target_chat_id = os.getenv("TARGET_CHAT_ID", "").strip() or None
        log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
        enable_auto_fill = _parse_bool(os.getenv("ENABLE_AUTO_FILL", "false"))
        auto_fill_max_chars = _parse_int("AUTO_FILL_MAX_CHARS", 512)
        auto_fill_rate_per_second = _parse_int("AUTO_FILL_RATE_PER_SECOND", 3)
        auto_fill_rate_per_minute = _parse_int("AUTO_FILL_RATE_PER_MINUTE", 10)
        auto_fill_blacklist_apps = _parse_csv_env(
            "AUTO_FILL_BLACKLIST_APPS",
            "Feishu,Lark,飞书",
        )

        missing = []
        if not app_id:
            missing.append("FEISHU_APP_ID")
        if not app_secret:
            missing.append("FEISHU_APP_SECRET")
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        if auto_fill_max_chars <= 0:
            raise ValueError("AUTO_FILL_MAX_CHARS must be greater than 0.")
        if auto_fill_rate_per_second <= 0:
            raise ValueError("AUTO_FILL_RATE_PER_SECOND must be greater than 0.")
        if auto_fill_rate_per_minute <= 0:
            raise ValueError("AUTO_FILL_RATE_PER_MINUTE must be greater than 0.")

        return cls(
            feishu_app_id=app_id,
            feishu_app_secret=app_secret,
            output_md_path=output_md_path,
            target_chat_id=target_chat_id,
            log_level=log_level,
            enable_auto_fill=enable_auto_fill,
            auto_fill_max_chars=auto_fill_max_chars,
            auto_fill_rate_per_second=auto_fill_rate_per_second,
            auto_fill_rate_per_minute=auto_fill_rate_per_minute,
            auto_fill_blacklist_apps=auto_fill_blacklist_apps,
        )


class MarkdownAppender:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, created_at: datetime, text: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        date_heading = f"## {created_at.strftime('%Y-%m-%d')}"
        lines = []
        if not self._last_heading_matches(date_heading):
            lines.append(date_heading)
            lines.append("")

        time_text = created_at.strftime("%H:%M:%S")
        lines.append(f"- {time_text}")
        lines.extend(self._indent_lines(text))
        lines.append("")

        with self.path.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
            fh.write("\n")

    def _last_heading_matches(self, expected_heading: str) -> bool:
        if not self.path.exists():
            return False

        try:
            content = self.path.read_text(encoding="utf-8")
        except OSError:
            return False

        for line in reversed(content.splitlines()):
            if line.startswith("## "):
                return line.strip() == expected_heading
            if line.strip():
                continue
        return False

    @staticmethod
    def _indent_lines(text: str) -> list[str]:
        return [f"  {line}" if line else "  " for line in text.splitlines()] or ["  "]


class ClipboardWriter:
    def copy(self, text: str) -> None:
        subprocess.run(
            ["pbcopy"],
            input=text.encode("utf-8"),
            check=True,
        )

    def read(self) -> str:
        result = subprocess.run(
            ["pbpaste"],
            check=True,
            capture_output=True,
        )
        return result.stdout.decode("utf-8")


class AutoFillRateLimiter:
    def __init__(self, per_second_limit: int, per_minute_limit: int) -> None:
        self.per_second_limit = per_second_limit
        self.per_minute_limit = per_minute_limit
        self.second_hits: deque[float] = deque()
        self.minute_hits: deque[float] = deque()

    def allow(self) -> bool:
        now = time.monotonic()
        self._trim(self.second_hits, now - 1)
        self._trim(self.minute_hits, now - 60)

        if len(self.second_hits) >= self.per_second_limit:
            return False
        if len(self.minute_hits) >= self.per_minute_limit:
            return False

        self.second_hits.append(now)
        self.minute_hits.append(now)
        return True

    @staticmethod
    def _trim(queue: deque[float], threshold: float) -> None:
        while queue and queue[0] < threshold:
            queue.popleft()


class FocusedInputAutoFiller:
    def __init__(
        self,
        clipboard: ClipboardWriter,
        max_chars: int,
        limiter: AutoFillRateLimiter,
        blacklist_apps: tuple[str, ...],
    ) -> None:
        self.clipboard = clipboard
        self.max_chars = max_chars
        self.limiter = limiter
        self.blacklist_apps = {app.lower() for app in blacklist_apps}
        self.logger = logging.getLogger("feishu_voice_input")

    def fill(self, text: str) -> None:
        fill_text = text[: self.max_chars]
        if not fill_text:
            self.logger.info("Skipped auto-fill because text is empty after truncation.")
            return

        frontmost_app = self._get_frontmost_app_name()
        if frontmost_app and frontmost_app.lower() in self.blacklist_apps:
            self.logger.info("Skipped auto-fill because frontmost app %r is blacklisted.", frontmost_app)
            return

        if not self.limiter.allow():
            self.logger.warning("Skipped auto-fill because rate limit was reached.")
            return

        original_clipboard = None
        try:
            original_clipboard = self.clipboard.read()
        except Exception as exc:
            self.logger.warning("Could not read current clipboard before auto-fill: %s", exc)

        try:
            self.clipboard.copy(fill_text)
            self._paste_into_focused_input()
            self.logger.info("Auto-filled focused input with %s characters.", len(fill_text))
        finally:
            if original_clipboard is not None:
                try:
                    time.sleep(0.1)
                    self.clipboard.copy(original_clipboard)
                except Exception as exc:
                    self.logger.warning("Failed to restore clipboard after auto-fill: %s", exc)

    def _get_frontmost_app_name(self) -> str:
        script = """
        tell application "System Events"
            name of first application process whose frontmost is true
        end tell
        """
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            stderr = result.stderr.strip() or "unknown osascript error"
            raise RuntimeError(
                "Could not determine frontmost app for auto-fill safety check. "
                f"Check macOS Accessibility permission. Details: {stderr}"
            )
        return result.stdout.strip()

    def _paste_into_focused_input(self) -> None:
        script = """
        tell application "System Events"
            keystroke "v" using command down
        end tell
        """
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            stderr = result.stderr.strip() or "unknown osascript error"
            raise RuntimeError(
                "Auto-fill failed. Check macOS Accessibility permission for the app that launches this process "
                f"(for example VS Code or Terminal). Details: {stderr}"
            )


class FeishuMessageSyncApp:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.logger = logging.getLogger("feishu_voice_input")
        self.markdown = MarkdownAppender(config.output_md_path)
        self.clipboard = ClipboardWriter()
        self.auto_filler = FocusedInputAutoFiller(
            clipboard=self.clipboard,
            max_chars=config.auto_fill_max_chars,
            limiter=AutoFillRateLimiter(
                per_second_limit=config.auto_fill_rate_per_second,
                per_minute_limit=config.auto_fill_rate_per_minute,
            ),
            blacklist_apps=config.auto_fill_blacklist_apps,
        )
        self.seen_message_ids: set[str] = set()

    def build_event_handler(self) -> lark.EventDispatcherHandler:
        return (
            lark.EventDispatcherHandler.builder("", "")
            .register_p2_im_message_receive_v1(self.handle_message)
            .build()
        )

    def handle_message(self, data: P2ImMessageReceiveV1) -> None:
        event = data.event
        if event is None or event.message is None:
            self.logger.warning("Skipped empty event payload.")
            return

        message = event.message
        message_id = message.message_id or ""
        if message_id and message_id in self.seen_message_ids:
            self.logger.info("Skipped duplicated message: %s", message_id)
            return

        if self.config.target_chat_id and message.chat_id != self.config.target_chat_id:
            self.logger.info(
                "Skipped chat %s because TARGET_CHAT_ID is %s.",
                message.chat_id,
                self.config.target_chat_id,
            )
            return

        if message.message_type != "text":
            self.logger.info("Skipped non-text message %s of type %s.", message_id, message.message_type)
            return

        text = self._extract_text(message.content)
        if not text:
            self.logger.info("Skipped empty text message %s.", message_id)
            return

        created_at = self._to_datetime(message.create_time)
        self.markdown.append(created_at=created_at, text=text)
        self.logger.info("Appended message %s to %s", message_id or "<no-id>", self.config.output_md_path)

        try:
            self.clipboard.copy(text)
            self.logger.info("Updated clipboard with latest text.")
        except Exception as exc:
            self.logger.warning("Clipboard update failed: %s", exc)

        if self.config.enable_auto_fill:
            try:
                self.auto_filler.fill(text)
            except Exception as exc:
                self.logger.warning("Auto-fill failed: %s", exc)

        if message_id:
            self.seen_message_ids.add(message_id)

    @staticmethod
    def _extract_text(content: Optional[str]) -> str:
        if not content:
            return ""
        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            return content.strip()
        return str(payload.get("text", "")).strip()

    @staticmethod
    def _to_datetime(timestamp_ms: Optional[int | str]) -> datetime:
        if not timestamp_ms:
            return datetime.now()
        try:
            return datetime.fromtimestamp(int(timestamp_ms) / 1000)
        except (TypeError, ValueError):
            logging.getLogger("feishu_voice_input").warning(
                "Unexpected create_time value %r, fallback to local time.",
                timestamp_ms,
            )
            return datetime.now()

    def run(self) -> None:
        self.logger.info("Starting Feishu long connection client.")
        if self.config.target_chat_id:
            self.logger.info("Filtering messages by chat_id=%s", self.config.target_chat_id)
        self.logger.info("Markdown output path: %s", self.config.output_md_path)
        self.logger.info("Auto-fill enabled: %s", self.config.enable_auto_fill)
        if self.config.enable_auto_fill:
            self.logger.info(
                "Auto-fill limits: max_chars=%s, per_second=%s, per_minute=%s, blacklist=%s",
                self.config.auto_fill_max_chars,
                self.config.auto_fill_rate_per_second,
                self.config.auto_fill_rate_per_minute,
                ",".join(self.config.auto_fill_blacklist_apps),
            )

        client = lark.ws.Client(
            self.config.feishu_app_id,
            self.config.feishu_app_secret,
            log_level=_to_lark_log_level(self.config.log_level),
            event_handler=self.build_event_handler(),
        )
        client.start()


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(name: str, default: int) -> int:
    raw_value = os.getenv(name, str(default)).strip()
    try:
        return int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw_value!r}.") from exc


def _parse_csv_env(name: str, default: str) -> tuple[str, ...]:
    raw_value = os.getenv(name, default)
    return tuple(item.strip() for item in raw_value.split(",") if item.strip())


def _to_lark_log_level(level_name: str) -> lark.LogLevel:
    mapping = {
        "DEBUG": lark.LogLevel.DEBUG,
        "INFO": lark.LogLevel.INFO,
        "WARNING": lark.LogLevel.WARNING,
        "ERROR": lark.LogLevel.ERROR,
    }
    return mapping.get(level_name, lark.LogLevel.INFO)


def configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s | %(message)s",
    )


def main() -> None:
    config = AppConfig.load()
    configure_logging(config.log_level)
    FeishuMessageSyncApp(config).run()
