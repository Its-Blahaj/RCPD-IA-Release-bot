# cases and appeals

Case management and appeals are separate modules. Both are enabled by default in the database module settings and can be toggled by a config administrator.

## Case management

Case commands require general IA authorization (`authorized_role_ids` or server administrator) and the Cases module to be enabled.

### Create a case

```
/ia-case-create title:<title> officer:<officer> description:<summary>
```

The bot creates a case reference in the format `IA-YYYY-NNNN`, for example `IA-2026-0001`.

### List recent cases

```
/ia-cases
```

The command displays up to 15 recent cases, including case code, title, officer, status, assigned investigator and last update date.

### View a case

```
/ia-case-view case_code:<case-code>
```

Displays the case summary and up to 10 recent internal notes. The response is ephemeral.

### Update a case

```
/ia-case-update case_code:<case-code> status:<status> assigned_user:<Discord-user-ID>
```

Supported statuses:

* `Open`
* `Under Investigation`
* `Pending Approval`
* `Closed`
* `Dismissed`
* `Reopened`

`assigned_user` is optional and must be a numeric Discord user ID when supplied.

### Add an internal note

```
/ia-case-note case_code:<case-code> note:<text>
```

Notes are stored with the actor's Discord user ID and timestamp. The case's update time is refreshed.

## Appeals

The Appeals module can be enabled or disabled with `/ia-module-toggle module:appeals enabled:<true|false>`.

### Submit an appeal

```
/ia-appeal release_reference:<release-or-case-reference> officer:<officer> reason:<reason>
```

The bot assigns an appeal reference such as `AP-0001`. In the supplied implementation, submission is available to server members when the Appeals module is enabled; review is restricted to configured approvers.

### List pending appeals

```
/ia-appeals
```

Only configured approvers (or server administrators) can list pending appeals. The command shows up to 10 pending items.

### Decide an appeal

```
/ia-appeal-decide appeal_id:<id> decision:<Uphold|Grant|Dismiss> note:<text>
```

The stored decision values are `Uphold`, `Granted` and `Dismissed`. The reviewer ID, note and update timestamp are recorded.

## History and records

`/ia-officer-history officer_name:<name>` searches stored case, release and appeal records for the supplied officer name. It is a text/name lookup, not a Discord member selector.

Case notes and appeal reasons may contain sensitive internal information. Restrict command access and do not post case details in public channels.
