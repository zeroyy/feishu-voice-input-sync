from __future__ import annotations

import json
import logging
import os
import subprocess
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

    @classmethod
    def load(cls) -> "AppConfig":
        load_dotenv()

        app_id = os.getenv("FEISHU_APP_ID", "").strip()
        app_secret = os.getenv("FEISHU_APP_SECRET", "").strip()
        output_md_path = Path(os.getenv("OUTPUT_MD_PATH", "./data/notes.md")).expanduser()
        target_chat_id = os.getenv("TARGET_CHAT_ID", "").strip() or None
        log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()

        missing = []
        if not app_id:
            missing.append("FEISHU_APP_ID")
        if not app_secret:
            missing.append("FEISHU_APP_SECRET")
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        return cls(
            feishu_app_id=app_id,
            feishu_app_secret=app_secret,
            output_md_path=output_md_path,
            target_chat_id=target_chat_id,
            log_level=log_level,
        )


class MarkdownAppender:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, created_at: datetime, source: str, text: str, chat_type: str, chat_id: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        date_heading = f"## {created_at.strftime('%Y-%m-%d')}"
        lines = []
        if not self._last_heading_matches(date_heading):
            lines.append(date_heading)
            lines.append("")

        time_text = created_at.strftime("%H:%M:%S")
        lines.append(f"- {time_text} | {source} | {chat_type} | {chat_id}")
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


class FeishuMessageSyncApp:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.logger = logging.getLogger("feishu_voice_input")
        self.markdown = MarkdownAppender(config.output_md_path)
        self.clipboard = ClipboardWriter()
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
            self.logger.info("Skipped chat %s because TARGET_CHAT_ID is %s.", message.chat_id, self.config.target_chat_id)
            return

        if message.message_type != "text":
            self.logger.info("Skipped non-text message %s of type %s.", message_id, message.message_type)
            return

        text = self._extract_text(message.content)
        if not text:
            self.logger.info("Skipped empty text message %s.", message_id)
            return

        created_at = self._to_datetime(message.create_time)
        source = self._sender_label(event.sender)
        chat_type = message.chat_type or "unknown"
        chat_id = message.chat_id or "unknown"

        self.markdown.append(created_at=created_at, source=source, text=text, chat_type=chat_type, chat_id=chat_id)
        self.logger.info("Appended message %s to %s", message_id or "<no-id>", self.config.output_md_path)

        try:
            self.clipboard.copy(text)
            self.logger.info("Updated clipboard with latest text.")
        except Exception as exc:
            self.logger.warning("Clipboard update failed: %s", exc)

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

    @staticmethod
    def _sender_label(sender) -> str:
        if sender is None or sender.sender_id is None:
            return "unknown_sender"

        sender_id = sender.sender_id
        for candidate in (sender_id.open_id, sender_id.user_id, sender_id.union_id):
            if candidate:
                return candidate
        return "unknown_sender"

    def run(self) -> None:
        self.logger.info("Starting Feishu long connection client.")
        if self.config.target_chat_id:
            self.logger.info("Filtering messages by chat_id=%s", self.config.target_chat_id)
        self.logger.info("Markdown output path: %s", self.config.output_md_path)

        client = lark.ws.Client(
            self.config.feishu_app_id,
            self.config.feishu_app_secret,
            log_level=_to_lark_log_level(self.config.log_level),
            event_handler=self.build_event_handler(),
        )
        client.start()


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
