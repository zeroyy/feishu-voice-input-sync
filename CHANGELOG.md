# Changelog

All notable changes to this project are documented in this file.

## [0.2.1] - 2026-03-19

### Changed

- Reworked the requirements document into a current-version baseline that matches the implemented product behavior.
- Renamed the macOS startup documentation to better reflect the script-first startup model.

## [0.2.0] - 2026-03-19

### Added

- Added automatic clipboard sync for the latest Feishu text message.
- Added optional automatic paste into the currently focused input field.
- Added app blacklist support for auto-fill to avoid feeding content back into Feishu.
- Added `zsh` startup scripts for background start, stop, and status checks.
- Added `.command` launchers for double-click startup on macOS.
- Added macOS startup documentation and GitHub publishing documentation.

### Changed

- Simplified Markdown note format to include only time and message body.
- Standardized background and service log locations under `~/Library/Logs/FeishuVoiceInputSync`.
- Updated project docs to reflect the recommended startup path when auto-fill is enabled.
- Kept `launchd` support, but repositioned it as better suited for sync-only usage.

### Security

- Ensured `.env`, `.env.*`, local data, and virtualenv artifacts remain ignored by Git.

## [0.1.0] - 2026-03-18

### Added

- Initial open source release.
- Feishu long-connection listener for `im.message.receive_v1`.
- Markdown append workflow for incoming text messages.
- Basic local configuration via `.env`.
