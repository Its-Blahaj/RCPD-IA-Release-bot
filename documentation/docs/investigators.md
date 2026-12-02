# investigators

Investigator tools are provided by `cogs/investigators.py`.

## Configure IA personnel roles

In `config/config.json`, set:

```json
"investigator_settings": {
  "ia_role_ids": [123456789012345678],
  "profile_moderator_role_ids": [],
  "rank_role_mapping": {}
}
```

* `ia_role_ids` defines the roles used to identify current IA personnel.
* `profile_moderator_role_ids` defines moderators who can edit special profile information and assign work to another investigator.
* `rank_role_mapping` is a compatibility mapping for rank names to role IDs. Database-linked ranks configured in `/ia-config` are checked first.

## Commands

### `/ia-profile investigator:<member>`

Shows the investigator profile, including configured rank and timezone-related information. If no member is supplied, the command displays the caller's profile. IA personnel can view another IA member's profile; members can view their own profile if they are currently IA personnel.

### `/ia-profile-edit timezone:<IANA timezone>`

Allows an IA member to set their own timezone. Use an IANA timezone name such as `Europe/Berlin` or `America/New_York`.

### `/ia-special-info investigator:<member> information:<text>`

Allows a profile moderator, config moderator or server administrator to set or clear special information on an investigator's profile. Use `clear`, `remove` or `none` as the information value to clear it. Maximum length is 1,000 characters.

### `/ia-investigators`

Lists current members with one of the configured IA roles, including their resolved rank and recorded IA join date. The command is restricted to IA personnel.

### `/ia-claim officer:<member> case_code:<optional> assigned_investigator:<optional>`

Creates an investigator claim/assignment for an officer. By default, the invoking investigator is the assignee. Assigning another investigator requires profile moderator permissions and a valid case code. The selected assignee must have a configured IA role.

The command updates the case's `assigned_to` field when a case code is supplied and sends an assignment summary with the investigator's local time information.

### `/ia-investigator-sync`

Initializes profiles for current holders of configured IA roles. New profile join dates are marked as **estimated**, because Discord does not provide historical role-assignment dates. Existing profile dates are preserved. Only configured profile moderators, config moderators or server administrators can run this command.

## Automatic role history

When a member gains or loses a configured IA role, the bot records the role change in `investigator_role_history`. A profile is initialized when a tracked role is first added. This depends on the bot receiving member update events and the Members intent being enabled.

## Profile data

The investigator module stores:

* Discord user ID.
* IA join timestamp and whether the date is tracked or estimated.
* IANA timezone.
* Special information.
* Role addition/removal history.
* Investigator-to-officer claims and optional case reference.
