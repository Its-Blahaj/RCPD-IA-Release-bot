# README

Welcome to the documentation for the **RCPD Internal Affairs (IA) Bot**. This GitBook describes the bot features present in the supplied project and the accompanying **RCPD Message Studio** integration.

Use the navigation in [`SUMMARY.md`](summary.md) to browse the documentation.

> **Version note:** This documentation is based on the latest RCPD-IA-Release-bot version with the supplied Message Studio v2 patch. Some older README statements in the base project are superseded by the Message Studio v2 integration.

## What the bot does

* Creates official IA releases from configured templates and an Excel violation matrix.
* Supports configurable ranks, template version history, and approval workflows.
* Tracks investigation cases, internal notes, appeals, investigator profiles, and assignments.
* Provides statistics, audit history, maintenance mode, and backup/restore commands.
* Includes a browser-based Message Studio for composing and publishing regular Discord messages and embeds to a selected RCPD text channel.

## Start here

1. Read [Installation](installation.md).
2. Configure [Roles and permissions](docs/permissions.md).
3. Review [Configuration files](docs/configuration.md).
4. Learn the [Commands](docs/commands.md).
5. Set up [Message Studio](message-studio.md) if you want browser-based message creation.

## Important

The bot stores IA operational records in a local SQLite database. Keep regular backups, protect the hosting environment, and never publish your `.env` file or Discord credentials.
