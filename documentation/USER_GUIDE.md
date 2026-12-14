# RCPD Internal Affairs — User Guide

This guide is for RCPD members and Internal Affairs personnel using the bot in Discord. It does not require programming knowledge.

## 1. Getting started

1. Open the RCPD Discord server.
2. Type `/` in a message box to open Discord's command picker.
3. Search for the command you need, such as `/ia-release` or `/ia-profile`.
4. Fill in the requested fields and submit the command.
5. If the bot says you do not have permission, contact an IA supervisor or server administrator. Do not repeatedly retry the command.

Some commands are restricted to IA personnel, configured moderators, approvers, or server administrators. Available commands depend on your server roles.

## 2. Creating an IA release

Use `/ia-release` when an official release needs to be recorded.

1. Start `/ia-release`.
2. Select the release type or configured template.
3. Select the correct RCPD member whenever the command offers a Discord member picker. This links the record to the correct account.
4. Choose the rank and case reference if requested.
5. Select the applicable violations and enter the required reasons or disciplinary action.
6. Review the preview carefully before submitting.

A release may be published immediately or sent for approval. This depends on the selected template and the configured approval rules.

**Important:** A release marked as pending has not yet been published. Do not create a duplicate release just because it is waiting for approval.

## 3. Approvals

If a release requires approval:

- It is saved as pending and is not published to the release channel yet.
- Authorized reviewers can check `/ia-approvals`.
- A reviewer can approve or reject it using the review controls or `/ia-approval-decide`.
- Once approved, the bot publishes the release according to the configured workflow.
- If the review channel is unavailable, reviewers may still process the pending item through the slash commands.

Only authorized approvers should make approval decisions. Include a clear decision note when requested.

## 4. Viewing the official violation matrix

Use `/ia-matrix` to browse every non-empty worksheet in the current policy workbook without opening or downloading the Excel file. This includes offense categories as well as procedure and general-rule worksheets.

1. Run `/ia-matrix`.
2. Choose a policy category from the dropdown.
3. Read the offense ID, offense description, severity, and listed disciplinary guidance.
4. Use **Previous** and **Next** to browse additional entries.

The matrix is a reference. Apply the current department policy and the facts of the case; do not treat a listed progression as an automatic outcome.

The administrative WebPanel also contains a read-only **Policy Matrix** page.

## 5. Random evaluation notices

Authorized IA personnel can use `/ia-evaluation-notice` to send a member a direct message stating that they have been selected for a routine random evaluation.

1. Run `/ia-evaluation-notice`.
2. Select the intended RCPD member in the `target` field.
3. Submit the command.
4. The bot sends the notice by DM and identifies the person who issued it.
5. If the member cannot receive DMs, the bot reports the delivery failure.

The recipient should contact the issuing representative to arrange the evaluation. The notice is an administrative request, not a disciplinary finding.

## 6. Investigator profiles

IA personnel can use:

- `/ia-profile` — view your own investigator profile.
- `/ia-profile investigator:@Member` — view another IA member's profile when permitted.
- `/ia-profile-edit timezone:Europe/Berlin` — set your own IANA timezone.
- `/ia-investigators` — list current IA role holders.
- `/ia-claim` — record an officer contact/claim or assign an investigator to an existing case, subject to role permissions.

A profile may show the investigator's rank, IA join date, timezone, local time, workload statistics, and special information. A join date marked **estimated** is not an exact verified date.

## 7. Investigation cases

Use the following commands when you are authorized to manage cases:

- `/ia-case-create` — create a case.
- `/ia-cases` — list recent cases.
- `/ia-case-view` — view a case and its notes.
- `/ia-case-update` — update status or assignment.
- `/ia-case-note` — add an internal note.

Use the existing case reference when discussing a case. Keep notes factual, relevant, and professional. Internal notes should not be posted in public channels.

## 8. Appeals

- `/ia-appeal` — submit an appeal where the workflow permits it.
- `/ia-appeals` — view pending appeals as an authorized reviewer.
- `/ia-appeal-decide` — record an appeal decision if you have reviewer permissions.

An appeal is a review request; submitting one does not automatically reverse the original release.

## 9. Message Studio

Use `/ia-embed-builder` to open the browser-based Message Studio. Sign in with Discord when prompted.

The current integrated editor supports:

- Message text and multiple embeds.
- Embed titles, descriptions, URLs, accent colors, author and footer information.
- Thumbnail and image URLs, timestamps, and up to 25 fields per embed.
- Link buttons.
- Components V2 layouts, including text displays, containers, separators, sections, media galleries, buttons, and select menus.
- Live Discord-style preview.
- JSON import/export.
- Saving and loading local drafts.
- Publishing to a channel where you and the bot have permission.

For a custom sender name or avatar, the bot needs **Manage Webhooks** in the destination channel. Components V2 messages use the bot identity.

Always double-check the destination channel and preview before publishing. The editor prevents automatic mentions when publishing.

## 10. WebPanel

The administrative WebPanel is restricted to server administrators and configured IA configuration moderators.

It includes:

- Overview and system status.
- Release, case, appeal, and investigator management.
- Officer Records, which gathers all recorded releases, cases, appeals, and available notes for a subject.
- The read-only Policy Matrix viewer.
- Templates, ranks, settings, modules, and bot presence.
- Audit logs, command reference, and backups.
- Message Studio.

Use **Officer Records** to search for a subject and inspect the full data available in the IA database. Access to this information is restricted; do not share screenshots or exports outside authorized IA channels.

## 11. Good practice and troubleshooting

- Select Discord members rather than typing names when a member picker is available.
- Check the subject, case reference, template, and channel before submitting.
- Do not share private case data in public channels.
- If a command is missing, check your role permissions and whether the bot is online.
- If a DM fails, the recipient may have disabled server-member DMs.
- If a release is pending, check `/ia-approvals` instead of submitting it again.
- If the violation matrix cannot load, notify an IA administrator so the workbook can be checked and reloaded.
- For account, access, or data issues, contact an IA supervisor or server administrator.
