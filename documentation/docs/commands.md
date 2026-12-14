# commands

All commands below are Discord slash commands and are intended to be used inside the RCPD server. Discord may display parameters as option fields rather than in the exact text form shown here.

## Help and releases

| Command                                      | Purpose                                                                   | Access                                           |
| -------------------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------ |
| `/help`                                      | Opens the interactive categorized command directory                       | Server members                                   |
| `/ia-release`                                | Starts the official release creation flow                                 | Server administrators or `authorized_role_ids`   |
| `/ia-config`                                 | Opens the private configuration panel                                     | Server administrators or `config_admin_role_ids` |
| `/ia-reload-config`                          | Reloads and validates config, templates, punishments and the Excel matrix | Server administrators only                       |
| `/ia-template-duplicate source_key new_name` | Duplicates a template under a new name                                    | Config administrators; Templates module enabled  |
| `/ia-template-delete template_key`           | Disables a custom template while retaining its history                    | Config administrators; Templates module enabled  |
| `/ia-rank-role-check enabled`                | Toggles linked-rank role validation                                       | Config administrators                            |
| `/ia-embed-builder`                          | Returns the browser Message Studio link                                   | Server administrators or `config_admin_role_ids` |
| `/ia-matrix`                                  | Opens a private, paginated browser for every worksheet in the Excel policy workbook | Configured IA personnel |\n| `/ia-evaluation-notice target`                | DMs the selected member an official random-evaluation notice              | Server administrators or `authorized_role_ids` |

## Approvals

| Command                                          | Purpose                               | Access                             |
| ------------------------------------------------ | ------------------------------------- | ---------------------------------- |
| `/ia-approvals`                                  | Lists up to 15 pending releases       | Approvers or server administrators |
| `/ia-approval-decide release_id decision reason` | Approves or rejects a pending release | Approvers or server administrators |

`decision` is `approve` or `reject`. A rejection reason is required.

## Cases

| Command           | Parameters                                      | Purpose                                                 |
| ----------------- | ----------------------------------------------- | ------------------------------------------------------- |
| `/ia-case-create` | `title`, `officer`, optional `description`      | Creates a case and returns an `IA-YYYY-NNNN` code       |
| `/ia-cases`       | None                                            | Lists up to 15 recent cases                             |
| `/ia-case-view`   | `case_code`                                     | Shows a case summary and recent notes                   |
| `/ia-case-update` | `case_code`, `status`, optional `assigned_user` | Changes status and optionally assigns a Discord user ID |
| `/ia-case-note`   | `case_code`, `note`                             | Adds an internal note                                   |

Case statuses: `Open`, `Under Investigation`, `Pending Approval`, `Closed`, `Dismissed`, `Reopened`.

## Appeals and officer history

| Command               | Parameters                               | Purpose                                         | Access                                                     |
| --------------------- | ---------------------------------------- | ----------------------------------------------- | ---------------------------------------------------------- |
| `/ia-appeal`          | `release_reference`, `officer`, `reason` | Submits an appeal                               | Server member; Appeals module enabled                      |
| `/ia-appeals`         | None                                     | Lists pending appeals                           | Approvers or server administrators; Appeals module enabled |
| `/ia-appeal-decide`   | `appeal_id`, `decision`, `note`          | Decides an appeal                               | Approvers or server administrators; Appeals module enabled |
| `/ia-officer-history` | `officer_name`                           | Shows matching case, release and appeal history | Server administrators or `authorized_role_ids`             |

Appeal decision options: `Uphold`, `Grant` or `Dismiss`.

## Investigator commands

| Command                 | Parameters                                                        | Purpose                                          | Access                                                                 |
| ----------------------- | ----------------------------------------------------------------- | ------------------------------------------------ | ---------------------------------------------------------------------- |
| `/ia-profile`           | Optional `investigator` member                                    | Views an investigator profile                    | IA personnel; viewing another member requires IA access                |
| `/ia-profile-edit`      | `timezone`                                                        | Sets the caller's timezone                       | IA personnel                                                           |
| `/ia-special-info`      | `investigator`, `information`                                     | Sets/clears profile special information          | Profile moderators, config moderators or administrators                |
| `/ia-investigators`     | None                                                              | Lists current IA role holders                    | IA personnel                                                           |
| `/ia-claim`             | `officer`, optional `case_code`, optional `assigned_investigator` | Creates an investigator assignment               | IA personnel; assigning another investigator requires moderator access |
| `/ia-investigator-sync` | None                                                              | Initializes profiles for current IA role holders | Profile moderators, config moderators or administrators                |

## Statistics and operations

| Command              | Parameters                                        | Purpose                                            | Access                                         |
| -------------------- | ------------------------------------------------- | -------------------------------------------------- | ---------------------------------------------- |
| `/ia-stats`          | Optional `start_date`, `end_date`, `investigator` | Period report for releases, cases and appeals      | IA personnel                                   |
| `/ia-stats-overview` | None                                              | Overall IA statistics                              | Server administrators or `authorized_role_ids` |
| `/ia-audit`          | None                                              | Shows recent audit activity                        | Config administrators or approvers             |
| `/ia-backup`         | None                                              | Creates and sends a ZIP backup                     | Config administrators                          |
| `/ia-restore`        | `backup` attachment                               | Restores a prior bot backup after confirmation     | Config administrators                          |
| `/ia-module-toggle`  | `module`, `enabled`                               | Enables/disables `cases`, `appeals` or `templates` | Config administrators                          |
| `/ia-maintanance`    | `enabled`, optional `message`                     | Enables/disables maintenance mode                  | Config administrators                          |

The command name is currently spelled `/ia-maintanance` in the code. Use that exact spelling in Discord.

## Notes about command responses

Many operational responses are ephemeral, meaning only the person who ran the command can see them. Publishing commands send the final release/message to the configured or selected destination channel. If a command is missing, check that the bot started without errors and that slash commands have synced. A numeric `GUILD_ID` in `.env` enables faster guild-specific sync.
