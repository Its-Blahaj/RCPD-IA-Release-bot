# overview

The RCPD IA Bot is a Discord bot for Internal Affairs administration and communication. It combines release publishing with record-keeping and moderation workflows.

## Main modules

| Module             | Purpose                                                                        | Main commands / interface                                                                                        |
| ------------------ | ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| Releases           | Publish disciplinary, investigation, clearance, retirement and custom releases | `/ia-release`                                                                                                    |
| Configuration      | Set channels, roles, embed defaults, templates, ranks and approval rules       | `/ia-config`                                                                                                     |
| Templates          | Create, edit, preview, duplicate and disable release templates                 | `/ia-config`, `/ia-template-duplicate`, `/ia-template-delete`                                                    |
| Approvals          | Hold configured releases until an authorized reviewer approves them            | `/ia-approvals`, `/ia-approval-decide`                                                                           |
| Cases              | Create and track investigation cases and internal notes                        | `/ia-case-create`, `/ia-cases`, `/ia-case-view`, `/ia-case-update`, `/ia-case-note`                              |
| Appeals            | Receive and review appeals                                                     | `/ia-appeal`, `/ia-appeals`, `/ia-appeal-decide`                                                                 |
| Investigator tools | Profiles, timezone information, IA roster, claims and assignments              | `/ia-profile`, `/ia-profile-edit`, `/ia-special-info`, `/ia-investigators`, `/ia-claim`, `/ia-investigator-sync` |
| Reporting          | Period statistics, overview statistics and audit events                        | `/ia-stats`, `/ia-stats-overview`, `/ia-audit`                                                                   |
| Operations         | Reload, maintenance, module toggles and backup/restore                         | `/ia-reload-config`, `/ia-maintanance`, `/ia-module-toggle`, `/ia-backup`, `/ia-restore`                         |
| Message Studio     | Browser editor with live preview and channel publishing                        | `/ia-embed-builder`                                                                                              |

## How data is stored

* `config/` contains JSON configuration, templates, punishment options and bot presence settings.
* `data/ia.sqlite3` stores structured operational records and template versions.
* `violations.xlsx` supplies offense categories and punishment data used by the release flow.
* `backups/` stores local backup ZIPs created by the bot.

The database and configuration live alongside the bot files on the machine/container running the bot. They are not automatically synchronized between multiple bot hosts.

## Discord requirements

The bot uses Discord application commands (slash commands) and member information. The project enables the Members intent in code. The Discord application must be invited with the `bot` and `applications.commands` scopes. See [Installation](/broken/pages/0d075e6dc1129c9f663b5e6ac01f0bb319d1824b) and [Roles and permissions](/broken/pages/6c74ab68ab699f9e47e895516dff7de3d9833210).
