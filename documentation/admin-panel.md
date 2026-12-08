# Admin Control Center

The full administrative control center is available at `https://your-public-domain.example/admin` after the same Discord OAuth2 login used by Message Studio.

## Included sections

- Overview metrics for releases, cases, appeals, approvals and investigators
- Audit log viewer (latest 250 records)
- Read-only release, case, appeal and investigator registers
- Release-template JSON editor
- Bot configuration editor for channels, role groups and release defaults
- Rotating presence and maintenance-mode editor
- A basic single-embed composer with Discord permission checks
- ZIP backup of configuration, SQLite IA records and the violation workbook

## Access

The panel uses the existing Message Studio authentication. Access is limited to server administrators and IDs listed in `config_admin_role_ids`. The server-side middleware checks access on every protected API request. OAuth2 environment variables and redirect URI remain the same as in `message-studio.md`.

## Notes and limitations

- The panel is an administrative companion to the existing bot, not a replacement for slash commands. Existing command permissions remain enforced by the bot.
- The release, case, appeal and investigator tables are read-only in this first panel implementation. Record mutations should continue through the existing bot workflows so their validation and review rules are preserved.
- Template edits are written to `config/templates.json`; use `/ia-reload-config` if the running bot has cached configuration.
- Presence settings are written to `config/status.json`. The status manager reads these during its rotation loop.
- Some settings take effect only after a reload or restart. Changes to OAuth credentials and environment variables require a process restart.
- Backups contain sensitive IA case data. Store them privately. `.env` and bot tokens are deliberately excluded.
- The Embed Editor publishes as the bot and suppresses automatic mentions. The existing Message Studio at `/` retains its richer editor, webhook identity options, multi-embed and link-button support.
