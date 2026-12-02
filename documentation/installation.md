# installation

## Requirements

The project README specifies:

* Python 3.10 or newer.
* `discord.py` 2.x.
* A Discord application/bot with the `bot` and `applications.commands` OAuth2 scopes.
* `violations.xlsx` in the same directory as `bot.py`.
* Bot permissions in channels where it must publish or review messages.

The supplied requirements file installs:

```
discord.py>=2.4.0,<3.0.0
python-dotenv>=1.0.0,<2.0.0
openpyxl>=3.1.0,<4.0.0
tzdata>=2024.1
aiohttp>=3.9.0,<4.0.0
```

`aiohttp` is required for the browser-based Message Studio integration.

## 1. Prepare the project

1. Stop any currently running copy of the bot.
2. Make a full copy of the existing bot folder before replacing files.
3. Upload/extract the project files while preserving the folder structure.
4. Confirm that `bot.py`, `core.py`, `cogs/`, `config/`, `requirements.txt` and `violations.xlsx` are present.
5. Rename `RENAME-ME-TO-.env.txt` to `.env`.

Do not upload `__pycache__` folders as part of a deployment. They are generated automatically by Python.

## 2. Configure the bot token and guild

At minimum, set:

```env
DISCORD_TOKEN=YOUR_BOT_TOKEN
GUILD_ID=YOUR_DISCORD_SERVER_ID
```

* `DISCORD_TOKEN` is the bot token from the Discord Developer Portal. Keep it secret.
* `GUILD_ID` is the Discord server ID. When set to a numeric ID, the bot syncs commands to that server for faster availability. If blank, commands are synced globally, which can take longer to appear.

## 3. Install dependencies

Windows:

```bat
py -m pip install -r requirements.txt
```

Linux / container:

```bash
python3 -m pip install -r requirements.txt
```

## 4. Start the bot

Windows:

```bat
py bot.py
```

Linux / container:

```bash
python3 bot.py
```

On first start, the bot initializes `data/ia.sqlite3`, creates the required database tables and seeds template version history from the installed templates.

## 5. Initial Discord setup

1. Ensure the bot is in the RCPD server.
2. Give it the permissions described in [Roles and permissions](/broken/pages/6c74ab68ab699f9e47e895516dff7de3d9833210).
3. Configure `config/config.json` role IDs and channel IDs.
4. Run `/ia-config` as a server administrator or configured config moderator.
5. Review the release channel, roles, templates, ranks and approval settings.
6. Run `/ia-reload-config` as a server administrator to validate the configuration and Excel offense matrix.

## Hosting panels (including Wispbyte)

For container hosting, the Message Studio server binds to `0.0.0.0`, not to the public allocation IP. Configure the allocated application port using `WEB_PORT`. The public HTTPS URL belongs in `WEB_BASE_URL`.

Example:

```env
WEB_HOST=0.0.0.0
WEB_PORT=11476
WEB_BASE_URL=https://ia.example.com
```

The current dashboard code sets its bind host to `0.0.0.0` internally. `WEB_HOST` is included in the example environment file for clarity but is not read by the current dashboard class. The hosting provider must route external HTTPS traffic to the container's allocated port, usually through its proxy/reverse-proxy feature. Do not assume that `http://PUBLIC-IP:PORT` is reachable unless the host exposes that port publicly.

## Updating

1. Stop the bot.
2. Back up the entire project folder and database.
3. Replace only the files supplied for the update, preserving `.env`, `data/`, `config/` and `violations.xlsx` unless the release explicitly requires a migration.
4. Reinstall requirements if they changed.
5. Start the bot and inspect the console log.
6. Test the changed feature in a private/test channel before using it operationally.

Never overwrite a production database without a backup.
