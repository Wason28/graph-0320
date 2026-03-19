# Node Types Overview

The `type` field of workflow nodes **can only use the node types defined below**.

## Complete Node Type List

| No. | Node Type | Purpose | Category |
|-----|-----------|---------|----------|
| 1 | `create` | Create new records in specified collection | Data Operations |
| 2 | `update` | Update existing records in specified collection | Data Operations |
| 3 | `destroy` | Delete records from specified collection | Data Operations |
| 4 | `query` | Query records from specified collection | Data Operations |
| 5 | `sql` | Execute SQL statements in database | Data Operations |
| 6 | `aggregate` | Count, sum, max, min, avg calculations on collection records | Data Operations |
| 7 | `parallel` | Run multiple branch processes in parallel | Control Flow |
| 8 | `loop` | Execute same operation on multiple data sets | Control Flow |
| 9 | `condition` | Decide "continue" or "exit" based on boolean result | Control Flow |
| 10 | `multi-conditions` | Multi-branch conditional judgment (switch mode) | Control Flow |
| 11 | `end` | Immediately end process and set end status | Control Flow |
| 12 | `delay` | Delay for a period then continue or exit | Control Flow |
| 13 | `request` | Send HTTP request to URL | Communication |
| 14 | `notification` | Send notification | Communication |
| 15 | `mailer` | SMTP email sending | Communication |
| 16 | `cc` | CC/todo notification | Communication |
| 17 | `action` | Trigger after request initiated via action button or API completes | Triggers |
| 18 | `collection` | Trigger when data in data table changes | Triggers |
| 19 | `schedule` | Trigger based on preset time conditions | Triggers |
| 20 | `script` | Execute JavaScript script in sandbox worker — currently unavailable in this project | Advanced |
| 21 | `manual` | Manual approval/intervention node | Advanced |
| 22 | `calculation` | Calculate expression based on calculation engine | Advanced |
| 23 | `variable` | Set/pass variable values | Advanced |
| 24 | `output` | Return a value from a called workflow / subflow to its caller | Advanced |
| 25 | `json-variable-mapping` | Map arbitrary JSON data to structured variables | Advanced |
| 26 | `json-query` | Transform or calculate values from complex JSON data | Advanced |
| 27 | `dateCalculation` | Date calculation pipeline | Advanced |

## Prohibitions

- Forbidden to use node types not in the above list
- Forbidden to guess or fabricate node types
- Forbidden to use undefined node types

If user requirements exceed the capabilities of the above node types, clearly inform the user of currently supported node types and suggest using existing node combinations to implement requirements.

## Practical Validation Checklist

- Always align node `type` with the exact runtime type above.
- Do not convert node types to kebab-case or camel variants not listed here.
- For plugin nodes (`parallel`, `loop`, `delay`, `script`, `manual`, `json-*`, `dateCalculation`), ensure related plugins are enabled in the target NocoBase app.
- Project-specific override: treat `script` as unavailable unless the JavaScript workflow plugin has been installed and confirmed.
