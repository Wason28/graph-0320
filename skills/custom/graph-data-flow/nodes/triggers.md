# Trigger Nodes

## 1. Post-Action Event Trigger (Action)

- **Purpose**: Trigger after request initiated via action button or API completes, such as after adding or updating data. Suitable for data processing, sending notifications after operations complete.
- **Core Parameters**:
  - `type`: Fixed value `'action'` (required), identifies trigger type
  - `collection`: Type string, required, data table identifier bound to trigger
  - `global`: Type boolean, optional, trigger mode, default `false`
    - `false`: Local mode, only triggers after action button or API bound to this workflow executes
    - `true`: Global mode, triggers after specified action (create/update) executes anywhere
  - `actions`: Type array, conditionally required (when `global` is `true`), specifies trigger action types. Options: `"create"`, `"update"`, default `[]`
  - `appends`: Type array, optional, related field paths to preload, default `[]`
  - `data`: Type object, optional, trigger data, used to specify specific record that triggers workflow
  - `userId`: Type number, optional, user ID performing operation
  - `roleName`: Type string, optional, role name of user performing operation

**Configuration Example**:
```json
{
  "type": "action",
  "title": "Trigger After Order Operation",
  "collection": "orders",
  "global": true,
  "actions": ["create", "update"],
  "appends": ["user", "products"],
  "data": "{{$context.data}}",
  "userId": "{{$context.user.id}}",
  "roleName": "admin"
}
```

---

## 2. Collection Event Trigger

- **Purpose**: Trigger when data in data table changes, such as after adding, updating, or deleting records. Unlike "post-action event", it monitors data changes rather than HTTP requests.
- **Core Parameters**:
  - `type`: Fixed value `'collection'` (required), identifies trigger type.
  - `collection`: Type string, required, bound data table identifier, format is `dataSource:tableName`.
  - `mode`: Type number, required, trigger timing. Options:
    - `1`: After record added
    - `2`: After record updated
    - `3`: After record added or updated
    - `4`: After record deleted
  - `changed`: Type array, optional, only triggers when selected fields change (only valid for update mode). If not selected, any field change will trigger.
  - `condition`: Type object, optional, only triggers when condition is met.
  - `appends`: Type array, optional, related field paths to preload.
  - `data`: Type object, conditionally required (when manually triggering), trigger data, used to specify specific record that triggers workflow.
  - Completeness requirement:
    - Always include `condition` (use `{}` when no condition)
    - Always include `appends` (use `[]` when no association preload)
    - If `mode` is `2` or `3`, explicitly provide `changed` (can be empty array)

**Configuration Example**:
```json
{
  "type": "collection",
  "config": {
    "collection": "main:orders",
    "mode": 3,
    "changed": ["status"],
    "condition": {
      "$and": [
        { "total": { "$gt": 100 } }
      ]
    },
    "appends": ["user"],
    "data": "{{$context.data}}"
  }
}
```

---

## 3. Schedule Event Trigger

- **Purpose**: Trigger based on preset time conditions. Suitable for one-time or periodic tasks, such as scheduled notifications, data cleanup, etc.
- **Core Parameters**:
  - `type`: Fixed value `'schedule'` (required), identifies trigger type.
  - `config.mode`: Type number, required, mode.
    - `0`: Based on specific date (fixed time point)
    - `1`: Based on data table date field
  - `config.repeat`: Type `string | number | null`.
    - `string`: cron expression, must include second field, e.g. `0 0 5 * * *` means every day at 05:00.
    - `number`: fixed interval in milliseconds, e.g. `86400000` means every 24 hours.
    - `null`: run once (no repeat).
  - `config.limit`: Type `number | null`, maximum repeat times, `null` means unlimited.
  - `config.endsOn`: Type `string | object | null`, end condition by fixed datetime or date field.
  - Completeness requirement:
    - Always include `startsOn`, `repeat`, `endsOn`, `limit` in saved config
  - When `mode` is `0` (static schedule):
    - `config.startsOn`: Type `string`, required, ISO datetime.
    - `config.repeat`: Optional, set repeat strategy.
    - `config.endsOn`: Optional, ISO datetime or null.
    - `config.limit`: Optional, number or null.
  - When `mode` is `1` (date-field schedule):
    - `config.collection`: Type `string`, required, collection name.
    - `config.startsOn`: Type `object`, required.
      - `field`: Type `string`, required, date/datetime field in collection.
      - `offset`: Type `number`, optional, offset value.
      - `unit`: Type `number`, optional, offset unit in milliseconds, allowed values:
        - `1000` (second)
        - `60000` (minute)
        - `3600000` (hour)
        - `86400000` (day)
    - `config.repeat`: Optional, cron string / interval ms / null.
    - `config.endsOn`: Optional, can be:
      - fixed datetime string
      - `{ "field": "...", "offset": number, "unit": number }`
      - `null`
    - `config.limit`: Optional, number or null.
    - `config.appends`: Type `string[]`, optional, preload associated fields.
  - Manual execution payload:
    - mode `0`: use `values.date`
    - mode `1`: use `values.data` (record id or record object)

**Configuration Example (mode=0, complete fields)**:
```json
{
  "type": "schedule",
  "enabled": true,
  "config": {
    "mode": 0,
    "startsOn": "2026-03-12T05:00:00.000Z",
    "repeat": "0 0 5 * * *",
    "endsOn": "2026-12-31T23:59:59.000Z",
    "limit": 200
  }
}
```

**Configuration Example (mode=1, complete fields)**:
```json
{
  "type": "schedule",
  "config": {
    "mode": 1,
    "collection": "bookings",
    "startsOn": {
      "field": "check_in_at",
      "offset": -1,
      "unit": 86400000
    },
    "repeat": null,
    "endsOn": {
      "field": "check_out_at",
      "offset": 0,
      "unit": 86400000
    },
    "limit": null,
    "appends": ["guest", "room"]
  }
}
```

**Configuration Example (fixed interval repeat)**:
```json
{
  "type": "schedule",
  "enabled": true,
  "config": {
    "mode": 0,
    "startsOn": "2026-03-12T05:00:00.000Z",
    "repeat": 3600000,
    "endsOn": null,
    "limit": 24
  }
}
```

**Practical Validation Checklist (important)**:
- Set `enabled` to `true`, otherwise workflow is saved but will not run.
- Use future datetime for `startsOn` and `endsOn`; expired windows may show as configured but never execute.
- For cron in advanced mode, always use 6 fields with seconds prefix, e.g. `0 0 5 * * *`.
- If UI cron selectors show red borders, first check `repeat` format and whether `mode` matches expected fieldset.
- `limit: null` means unlimited; if business needs finite runs, set explicit positive number.

---

## Trigger Completeness Checklist

- Do not persist minimal trigger config only for "runnable" status.
- `collection` trigger: keep `collection/mode/condition/appends`, and `changed` for mode `2`/`3`.
- `schedule` trigger: keep `mode/startsOn/repeat/endsOn/limit` together.
- `action` trigger: keep `collection/global/actions/appends` together.
- After create/update, read back flow detail and patch missing trigger fields if needed.
