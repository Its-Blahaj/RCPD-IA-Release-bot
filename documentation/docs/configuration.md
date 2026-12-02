# configuration

The bot's configuration is stored in JSON files under `config/`. Keep valid JSON syntax: double quotes around strings, commas between entries, and no trailing commas.

## `config/config.json`

| Key                                    | Type               | Purpose                                                                                                                       |
| -------------------------------------- | ------------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| `release_channel_id`                   | Discord channel ID | Default destination for official releases and the guild-resolution fallback used by Message Studio when `GUILD_ID` is not set |
| `authorized_role_ids`                  | Array of role IDs  | Roles allowed to create releases and use general IA functions                                                                 |
| `embed_color`                          | Hex color string   | Default embed color for bot-generated operational embeds                                                                      |
| `embed_footer`                         | String             | Default footer text for bot-generated embeds                                                                                  |
| `max_release_length`                   | Integer            | Maximum release text length setting used by the release flow                                                                  |
| `allow_custom_reasons_and_punishments` | Boolean            | Allows custom reason/punishment input in the release flow                                                                     |
| `config_admin_role_ids`                | Array of role IDs  | Roles allowed to configure the bot and use Message Studio                                                                     |
| `approval_role_ids`                    | Array of role IDs  | Roles allowed to approve releases and review appeals                                                                          |
| `approval_channel_id`                  | Discord channel ID | Destination for approval review notifications                                                                                 |
| `validate_rank_role`                   | Boolean            | When enabled, a selected Discord officer must have the linked rank role                                                       |
| `investigator_settings`                | Object             | Investigator role and rank settings                                                                                           |

### `investigator_settings`

* `ia_role_ids`: roles defining current IA personnel.
* `profile_moderator_role_ids`: roles allowed to moderate investigator profile information.
* `rank_role_mapping`: optional mapping of rank names to Discord role IDs for compatibility.

Use numeric Discord IDs, not role/channel names. To copy an ID, enable Developer Mode in Discord, then right-click the role/channel and choose **Copy ID**.

## `config/punishments.json`

Each entry uses a key, a display name and whether a duration is required. The supplied defaults are:

```json
{
  "warning": {"name": "Official Warning", "requires_duration": false},
  "suspension": {"name": "Suspension", "requires_duration": true},
  "termination": {"name": "Termination", "requires_duration": false},
  "blacklist": {"name": "Departmental Blacklist", "requires_duration": false}
}
```

The keys are also useful in approval-rule punishment triggers.

## `config/templates.json`

This file defines release templates. Each entry is keyed by a unique template key and contains a display name, message template and embed settings. Depending on the entry, it can also include flags such as `custom_template`, `approval_required` and `enabled`.

Common embed properties include:

* `title`, `description`, `color`
* `footer`, `author`
* `url`, `thumbnail`, `image`
* `author_icon_url`, `footer_icon_url`
* `fields` (up to 25 fields)

Template placeholders supported by the release renderer:

* `{officer}`
* `{rank}`
* `{case_reference}`
* `{reasons}`
* `{punishments}`

Use `/ia-config` to manage templates rather than editing JSON manually where possible. Changes made through the template editor are versioned in SQLite.

## `config/status.json`

Controls the rotating bot presence:

* `rotation_interval_seconds`: seconds between configured status entries.
* `statuses`: ordered list of presence entries. Each entry has `type`, `status` and `text`.
* Supported activity types in the status manager include `watching`, `listening`, `playing` and `competing`.
* Presence statuses include `online`, `idle`, `dnd` and `invisible`.
* `maintenance_mode`: whether maintenance mode is active.
* `maintenance_text`: activity text shown during maintenance.

Available dynamic text placeholders include `{member_count}`, `{guild_count}`, `{published_release_count}` and `{investigator_count}`.

## Environment file: `.env`

Core settings:

```env
DISCORD_TOKEN=
GUILD_ID=
```

Message Studio settings:

```env
DISCORD_CLIENT_ID=
DISCORD_CLIENT_SECRET=
WEB_BASE_URL=https://your-domain.example
WEB_SESSION_SECRET=replace-with-a-long-random-secret
WEB_PORT=11476
```

* `DISCORD_CLIENT_ID` and `DISCORD_CLIENT_SECRET` are the OAuth2 credentials of the same Discord application used for the bot.
* `WEB_BASE_URL` is the public base URL users visit, without a trailing slash.
* `WEB_SESSION_SECRET` must be a long, unpredictable secret used to sign login sessions.
* `WEB_PORT` is the port allocated by the hosting provider. If omitted, the dashboard falls back to `PORT`, then `8080`.

The current dashboard binds internally to `0.0.0.0`. `WEB_HOST` is not currently read by the dashboard code.

Never commit `.env` to Git or include it in public backups.

## Reloading configuration

After changing JSON files or replacing `violations.xlsx`, run `/ia-reload-config` as a server administrator. This reloads and validates the main JSON configuration, templates, punishments and Excel offense matrix. Restart the bot after changes that affect environment variables or Python code.
