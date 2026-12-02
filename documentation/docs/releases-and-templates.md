# releases and templates

## Creating a release

Use `/ia-release` in the RCPD server. The command is restricted to server administrators and members with a role in `authorized_role_ids`.

The interactive flow allows the authorized user to:

1. Choose a release type (built-in or enabled custom template).
2. Select the officer from Discord or enter a manual officer name where the flow offers that fallback.
3. Select a configured rank, or use the manual rank fallback if no ranks are configured.
4. Select offenses from the Excel violation matrix.
5. Select configured punishments or enter custom punishments when enabled.
6. Review a preview and publish, or cancel.

Published release messages are sent to `release_channel_id`. Automatic Discord mentions are suppressed for published release embeds to avoid unintended mass mentions.

## Excel violation matrix

`violations.xlsx` supplies the offense options.

Each worksheet intended for selection must contain these header columns:

* `ID`
* `Offense`
* `Severity`
* `Punishment`

Each matching worksheet is treated as an offense category. Worksheets without the expected headers are ignored for offense selection.

To update the matrix:

1. Replace `violations.xlsx` with the updated workbook, keeping the filename and location.
2. Run `/ia-reload-config`.
3. Check that the command reports the expected number of categories and offenses.

## Template placeholders

Use these placeholders in the message body or embed description:

| Placeholder        | Replaced with                                          |
| ------------------ | ------------------------------------------------------ |
| `{officer}`        | Officer display/name value entered in the release flow |
| `{rank}`           | Selected or entered rank                               |
| `{case_reference}` | Case reference value supplied by the release flow      |
| `{reasons}`        | Selected/custom reasons                                |
| `{punishments}`    | Selected/custom punishments                            |

Unknown placeholders cause template rendering to fail with a validation message.

## Managing templates

Open `/ia-config` → **Edit templates / embeds**.

The panel supports:

* Creating custom template types.
* Editing title, body, color, footer and author.
* Editing media URLs and icons.
* Editing up to 25 embed fields.
* Previewing templates.
* Duplicating templates.
* Disabling custom templates while retaining history.
* Browsing templates with pagination.

Use `/ia-template-duplicate source_key:<key> new_name:<name>` to duplicate a template. Use `/ia-template-delete template_key:<key>` to disable a custom template. The delete command does not erase its stored history.

Template changes made through the editor are recorded in the `template_versions` table in SQLite.

## Discord embed limits used by the template editor

* Maximum 25 fields per embed.
* Field name: maximum 256 characters.
* Field value: maximum 1,024 characters.
* Discord also applies overall embed limits. Keep descriptions and combined content within Discord's embed constraints.

Some advanced template settings are edited as a JSON list in the modal. Ensure the JSON is valid before saving.

## Ranks

Manage ranks in `/ia-config` → **Ranks**. Each rank can have:

* A display name.
* An optional linked Discord role ID.
* A sort order.

When a linked rank role is configured, the release flow can display the configured rank. If no ranks exist, a manual rank fallback is available.

Enable role validation with:

```
/ia-rank-role-check enabled:true
```

When validation is enabled, selecting a Discord member as the officer requires that member to have the linked rank role. Manual officer names cannot be checked against Discord roles.
