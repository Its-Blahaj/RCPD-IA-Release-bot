# approvals

The approval workflow can hold a release before publication. A release matching an approval rule is saved as pending and is not sent to the configured release channel until an authorized reviewer approves it.

## Configure approval rules

Open `/ia-config` → **Approval rules** and configure:

* **Template key:** the exact template key, or `*` to apply the rule to all templates.
* **Punishment triggers:** one or more punishment keys/names, such as `suspension`, `termination`, `blacklist`, or configured punishment display names.
* **Approver role IDs:** roles allowed to review the request.
* **Approval channel ID:** channel where review notifications should be sent.
* **Always require approval:** force approval for the selected template regardless of the other conditions.

The top-level `approval_role_ids` and `approval_channel_id` in `config/config.json` are the default reviewer roles and review channel settings used by the bot.

## Review a pending release

Reviewers can:

* Use review buttons in the configured approval channel while the view is active.
* Run `/ia-approvals` to list pending requests.
* Run `/ia-approval-decide release_id:<id> decision:<approve|reject> reason:<text>`.

A rejection requires a reason. Approval can include an optional note.

## If the approval channel is unavailable

The release is still queued as pending. Reviewers can use `/ia-approvals` and `/ia-approval-decide` to process it. Configure a valid review channel if you want notification messages and review buttons.

## Persistence limitation

Pending approval records are stored in SQLite. The interactive review-button view is time-limited and does not persist through a bot restart. If the view expires or the bot restarts, use the slash commands to review the pending release.
