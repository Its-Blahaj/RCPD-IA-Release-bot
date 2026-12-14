# message studio

Message Studio is an optional browser-based editor integrated with the bot. It lets authorized staff compose a Discord message, preview its appearance and publish it directly to a selected RCPD text channel.

It is designed for ordinary Discord message content, regular embeds and URL-only link buttons. It is **not** a complete implementation of every feature offered by message.style or Discord Components V2.

## Features in this release

* Discord OAuth2 sign-in.
* Access restricted to server administrators and roles in `config_admin_role_ids`.
* Destination channel picker grouped by Discord category.
* Only text channels where both the signed-in user and the bot can view and send messages are listed.
* Optional message content (up to 2,000 characters).
* Optional webhook display name and avatar URL.
* Up to 10 embeds per message.
* Embed title, description, URL and color.
* Author name, URL and icon.
* Footer text and icon.
* Thumbnail and large image URLs.
* Embed fields (up to 25 per embed) with inline setting.
* ISO 8601 timestamps.
* Up to 25 URL-only link buttons, arranged in up to five rows (maximum five buttons per row).
* Discord-style live preview.
* JSON import and export for the message payload.
* Save/load one draft in the current browser using local storage.

## Open the editor

1. Complete the OAuth2 setup below.
2. Restart the bot.
3. Run `/ia-embed-builder` in the RCPD server.
4. Click the private link returned by the command.
5. Choose **Continue with Discord** and authorize the application.

The bot command itself is restricted to server administrators and configured config roles. The website independently checks that the signed-in user is a member of the configured RCPD guild and has one of those permissions.

## OAuth2 setup

In the Discord Developer Portal, open the same application used by the bot.

Set these environment variables:

```env
DISCORD_CLIENT_ID=YOUR_APPLICATION_CLIENT_ID
DISCORD_CLIENT_SECRET=YOUR_APPLICATION_CLIENT_SECRET
WEB_BASE_URL=https://your-public-domain.example
WEB_SESSION_SECRET=YOUR_LONG_RANDOM_SECRET
WEB_PORT=11476
```

Add this exact OAuth2 redirect URI to the application's OAuth2 redirect list:

```
https://your-public-domain.example/auth/callback
```

The application requests the `identify` scope for login. The bot separately resolves the member in the RCPD guild to check roles and permissions.

### Hosting and networking

* The dashboard binds to `0.0.0.0` inside the container.
* `WEB_PORT` must match the port allocated by the hosting provider.
* `WEB_BASE_URL` must be the public HTTPS address users open, without a trailing slash.
* Configure the host's proxy/reverse proxy so public HTTPS requests reach the dashboard's allocated container port.
* Do not set the bind host to the public allocation IP. That IP may not be assigned inside the container.
* The current dashboard code does not read `WEB_HOST`; its bind host is hard-coded to `0.0.0.0`.

## Publishing permissions

For the selected channel:

* The signed-in user needs View Channel and Send Messages.
* The bot needs View Channel and Send Messages.
* If a custom sender name or avatar is set, the bot also needs Manage Webhooks.

If custom sender identity is not used, the bot sends the message directly as itself. If a custom sender name or avatar is supplied, the dashboard creates a temporary webhook, sends the message through it and attempts to delete the webhook afterwards.

## Embed limits and validation

The dashboard validates payloads before sending. Important limits include:

| Element                  |            Limit |
| ------------------------ | ---------------: |
| Message content          | 2,000 characters |
| Embeds per message       |               10 |
| Embed title              |   256 characters |
| Embed description        | 4,096 characters |
| Fields per embed         |               25 |
| Field name               |   256 characters |
| Field value              | 1,024 characters |
| Footer text              | 2,048 characters |
| Author name              |   256 characters |
| Link buttons per message |               25 |
| Link button label        |  1–80 characters |
| Buttons per row          |                5 |
| Button rows              |                5 |
| Combined embed text      | 6,000 characters |

Image, thumbnail, embed and button URLs must be HTTP(S) URLs. Timestamps must be ISO 8601 values.

## JSON import/export

The JSON tab lets you export the current editable message payload or paste a compatible JSON object and apply it to the editor. Channel selection and sender identity remain controlled by the dedicated UI controls, rather than the JSON editor.

The payload includes message content, embeds and URL buttons. Treat imported JSON as untrusted input and review it before publishing.

## Drafts

The Save draft and Load draft controls use browser `localStorage`. This is a local browser draft, not a server-side or cloud-synchronized template. It will not automatically follow the user to another browser or device.

## Current limitations

The supplied Message Studio v2 code does not implement:

* Interactive action buttons (custom IDs / bot callbacks).
* Select menus.
* Scheduled messages.
* Cloud-saved named templates or shared draft libraries.
* File uploads or attachments from the editor.
* Discord Components V2 / Media Galleries.
* Editing or deleting messages after publishing.
* A persistent publish history page in the web UI.

URL-only link buttons open their configured URL. They do not execute bot actions.

## Troubleshooting

See [Troubleshooting](/broken/pages/b246201456387f3d21cfec9c37021e21b146ad5e#message-studio).


## Feature scope

The integrated IA Message Studio currently provides a native editor for message content, multiple traditional embeds, link buttons, Components V2 layouts, live preview, JSON import/export, local draft save/load, and direct channel publishing. It is not a full deployment of every Embed Generator service feature. Features that require its separate Go backend and storage services—such as hosted saved-message history, recurring schedules, forms/webhooks, custom commands, AI assistant workflows, and subscription/entitlement management—are not represented as available in this IA build.
