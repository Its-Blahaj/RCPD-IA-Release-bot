# operations

## Statistics

### `/ia-stats`

Generates a report for a date range. `start_date` and `end_date` use `YYYY-MM-DD`; defaults are 30 days ago and today. An optional `investigator` member filter is available. The report includes published disciplinary releases, punishment counts, cases opened/closed and appeals reviewed. The report labels the reporting period as UTC.

Access is restricted to IA personnel (configured `ia_role_ids`, or general authorized access as implemented by the investigator cog).

### `/ia-stats-overview`

Shows the bot's overall stored statistics. Access is restricted to server administrators and `authorized_role_ids`.

## Audit log

`/ia-audit` displays the 15 most recent audit events. It is restricted to config administrators or approvers. The audit table stores actor ID, action, entity type, entity ID, details JSON and timestamp.

Actions include configuration/template changes, release decisions, case activity, appeals, assignments, module changes and backup operations where the code calls the audit helper.

## Module toggles

Use `/ia-module-toggle module:<cases|appeals|templates> enabled:<true|false>`.

Only config administrators can change module state. The setting is stored in SQLite. Disabling a module prevents its associated commands/flows from being used, but does not delete the records already stored for that module.

## Backups

Use `/ia-backup` as a config administrator. The bot creates a ZIP file under `backups/` and sends it to the requester through Discord.

The backup contains the files that exist from this list:

* `data/ia.sqlite3`
* `violations.xlsx`
* `config/config.json`
* `config/templates.json`
* `config/punishments.json`

The backup function does not include `.env` or the Discord bot token. It also does not currently include `config/status.json`.

Store backup ZIPs securely: they contain IA records and configuration.

## Restore

Use `/ia-restore backup:<ZIP attachment>` as a config administrator.

* The upload must be a ZIP created by `/ia-backup`.
* The Discord attachment must be 25 MB or smaller.
* The bot checks for required database/config files.
* A confirmation step is shown before restoration.
* A safety backup of the current state is created before active data is replaced.
* Restart the bot after a successful restore.

Do not attempt to restore an arbitrary ZIP. Keep an independent copy of the current data before performing a restore.

## Local storage and retention

The SQLite database is stored on the host running the bot. If the host/container is deleted or replaced without preserving `data/`, records may be lost. Configure persistent storage with your host and download backups regularly.
