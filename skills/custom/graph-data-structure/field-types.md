# Field Types

## Scalar Field Mapping

Use explicit `type` and `interface` pairs whenever possible.

| Business meaning | `type` | `interface` |
| --- | --- | --- |
| Short text | `string` | `input` |
| Long description | `text` | `textarea` |
| Integer | `integer` | `number` |
| Big integer | `bigInt` | `number` |
| Decimal / amount | `decimal` / `float` / `double` | `number` |
| Boolean flag | `boolean` | `checkbox` |
| Date only | `date` | `date` |
| Datetime | `datetime` / `datetimeNoTz` / `datetimeTz` | `datetime` |
| Time only | `time` | `time` |
| JSON payload | `json` | `json` |
| Password | `password` | `password` |
| Attachment | `attachment` | `attachment` |
| Email | `string` | `input` |
| Phone | `string` | `input` |
| URL | `url` | `url` |

## NocoBase Compatibility Note

In this project, do not create fields with `type=email` or `type=phone`.

Use:
- email-like business fields -> `type=string`, `interface=input`
- phone-like business fields -> `type=string`, `interface=input`

Then express email/phone semantics through:
- naming
- `uiSchema.title`
- validation rules such as `required`, `unique`, or pattern/length constraints when needed

## Practical Modeling Advice

### Text fields

- Use `string` for names, codes, titles, status labels
- Use `string` for email addresses and phone numbers in this repo
- Use `text` for remarks, descriptions, notes, message bodies

### Number fields

- Use `integer` for counts and quantities that should not contain decimals
- Use `decimal` or `double` for prices, amounts, rates, measurements

### Date/time fields

- Use `date` for pure calendar dates
- Use `datetime` for event timestamps, approval times, shipment times
- Use `time` only when the date component is intentionally irrelevant

### JSON fields

Use `json` only for truly flexible payloads. Do not use JSON to hide data that users will filter, sort, validate, or relate to elsewhere.

## Required Metadata

When creating a field, prefer including:
- `name`
- `type`
- `interface`
- `uiSchema.title`

Optional but common:
- `required`
- `unique`
- `defaultValue`

## Auto-Fill Behavior in This Repo

The tool layer can auto-fill:
- `interface` from `type`
- `uiSchema.title` from `name`

But the skill should still generate explicit values, because:
- explicit payloads are easier to audit
- relation fields need extra care
- verification is simpler when intent is visible in the request
