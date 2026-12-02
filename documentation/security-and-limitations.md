# security and limitations

## Sensitive data

The database may contain:

* Officer names and disciplinary release payloads.
* Investigation case summaries and internal notes.
* Appeal reasons and reviewer decisions.
* Investigator profiles, timezone settings and special information.
* Investigator role history and assignment/claim records.
* Audit events and Discord user IDs.

Treat the database and backups as sensitive operational records. Limit access to the bot host and backup storage.

## Credentials

* Never share or commit `.env`.
* Never expose `DISCORD_TOKEN`, `DISCORD_CLIENT_SECRET` or `WEB_SESSION_SECRET`.
* If a token or secret is exposed, rotate it in the relevant provider immediately and update the host environment.
* Use HTTPS for the public Message Studio URL.
* Use a long random `WEB_SESSION_SECRET`.

## Message safety

Release publishing and Message Studio suppress automatic mentions in their send operations. Still review the content, destination channel and links before publishing. Message Studio imports arbitrary JSON into the editor; do not publish payloads from unknown sources without checking them.

## Backups

The backup ZIP includes IA data. Store it privately, and do not upload it to public repositories or public file-sharing locations. The bot token is excluded from the generated backup.

## Operational limitations

* Case records are stored locally in SQLite; there is no remote database synchronization built into this project.
* Review-button views are time-limited and do not persist through restart. Slash-command review remains available for pending approvals.
* The bot does not automatically create a private approval/review channel. Create one in Discord, grant the bot access and configure `approval_channel_id`.
* The Message Studio browser draft is stored in the current browser's local storage, not in the cloud.
* Message Studio supports regular embeds and URL-only link buttons, not interactive action buttons, select menus, scheduled messages, attachments or Components V2.
* The Message Studio live preview is an approximation of Discord's rendering. Always verify the published result in Discord.
* The project uses Discord application commands. If commands do not appear immediately, check startup logs, `GUILD_ID`, and command synchronization.

## Responsible use

Use IA records only for legitimate internal administration. Follow your organization's retention, privacy and access policies. Do not expose private case notes or appeal details to public channels.
