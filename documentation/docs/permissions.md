# permissions

The bot uses several separate permission groups. Configure the correct role IDs in `config/config.json` and `investigator_settings`.

## Bot-side role groups

| Setting                                            | Who it controls                 | What it permits                                                                                                                                          |
| -------------------------------------------------- | ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `authorized_role_ids`                              | IA release / general IA access  | Use `/ia-release`, case-management commands, `/ia-stats-overview`, officer history and related IA operations that check the general authorization helper |
| `config_admin_role_ids`                            | Configuration moderators        | Use `/ia-config`, template administration, module toggles, backups/restores and the web Message Studio; server administrators are also allowed           |
| `approval_role_ids`                                | IA approvers                    | View pending approvals and decide releases; server administrators are also allowed                                                                       |
| `investigator_settings.ia_role_ids`                | Current IA personnel            | Access investigator tools and investigator-only statistics; role membership is tracked for history                                                       |
| `investigator_settings.profile_moderator_role_ids` | Investigator profile moderators | Edit special information and assign work to another investigator; server administrators and config moderators are also allowed                           |
| `investigator_settings.rank_role_mapping`          | Legacy rank-role mapping        | Optional compatibility mapping used when no database-linked rank resolves a member's rank                                                                |

A member can belong to more than one group. Server administrators bypass the relevant role checks where the code explicitly allows it.

## Discord channel permissions

At minimum, the bot needs:

* **View Channel** in channels it must read or publish to.
* **Send Messages** in channels where it posts releases, approval notifications or Message Studio messages.
* **Embed Links** where it sends embeds.
* **Read Message History** in review/release channels where history access is needed.
* **Manage Webhooks** only when Message Studio is asked to use a custom sender name or avatar.

For Message Studio, the signed-in user and the bot must both have View Channel and Send Messages in the destination channel. Only channels meeting these checks are listed by the channel picker.

## Discord Developer Portal

Invite the application with OAuth2 scopes:

* `bot`
* `applications.commands`

The bot code enables the Members intent. Enable the **Server Members Intent** in the Developer Portal if required for your bot/application configuration and member-related features.

## Security principle

Do not rely only on hiding a command or a dashboard link. The bot checks permissions again on the server when a command or web API request is processed. Keep role IDs accurate and review them when staff roles change.
