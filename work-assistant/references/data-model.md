# Data Model Reference

## WorkEntry (Main Record)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Auto | 8-character unique identifier (e.g., `a1b2c3d4`) |
| `date` | string | Yes | Work date in `YYYY-MM-DD` format. Can differ from `created_at` for backfilled entries. |
| `content` | string | Yes | Description of the work done |
| `type` | string | Yes | Work type (see enums below). Default: `other` |
| `duration` | string | No | Original duration input (e.g., `"1.5h"`, `"90m"`, `"2h30m"`) |
| `duration_minutes` | integer | No | Duration normalized to minutes (e.g., `90`). Auto-calculated from `duration`. |
| `status` | string | Yes | Current status (see enums below). Default: `in-progress` |
| `priority` | string | Yes | Priority level (see enums below). Default: `medium` |
| `created_at` | string | Auto | ISO 8601 timestamp when the record was created (includes timezone) |
| `updated_at` | string | Auto | ISO 8601 timestamp when the record was last modified |
| `tags` | string[] | No | Optional list of tags for categorization (e.g., `["backend", "auth"]`) |
| `note` | string | No | Optional free-text notes |

### Key Design Notes

- **`date` vs `created_at`**: These are independent. `date` is when the work happened (user-specified), while `created_at` is when the record was actually written. This supports backfilling entries.
- **`duration` dual fields**: The raw `duration` preserves the user's original input format, while `duration_minutes` provides a standardized integer for calculations and sorting.

---

## IndexEntry (Status Index)

Stored in `index-status.jsonl`. Only tracks entries with status ≠ `done`.

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Matches the WorkEntry `id` |
| `status` | string | Current status |
| `priority` | string | Current priority |
| `date` | string | Work date (for sorting) |
| `content` | string | Content snippet (for display without loading full entry) |
| `file` | string | Which worklog file contains the full entry (e.g., `worklog-2025-07.jsonl`) |

### Index Lifecycle

```
Entry created (status ≠ done)  →  ADD to index
Entry updated (status → done)  →  REMOVE from index
Entry updated (status changed) →  UPDATE in index
Entry updated (other fields)   →  UPDATE in index (if present)
```

---

## Config (config.json)

| Field | Type | Description |
|-------|------|-------------|
| `statuses` | string[] | Allowed status values |
| `types` | string[] | Allowed work type values |
| `priorities` | string[] | Allowed priority values |
| `default_priority` | string | Default priority when not specified |

---

## Enum Values (Defaults)

### Statuses
| Value | Meaning |
|-------|---------|
| `in-analysis` | Work is being analyzed/planned, not yet started |
| `in-progress` | Work is actively being done |
| `done` | Work is completed |

### Types
| Value | Meaning |
|-------|---------|
| `development` | Coding, implementation work |
| `meeting` | Meetings, calls, standups |
| `document` | Writing or reviewing documentation |
| `analysis` | Research, data analysis, investigation |
| `communication` | Emails, Slack, coordination |
| `support` | Helping others, troubleshooting, on-call |
| `test` | Testing, QA, verification |
| `other` | Anything that doesn't fit above |

### Priorities
| Value | Meaning |
|-------|---------|
| `high` | Urgent/critical work |
| `medium` | Normal priority (default) |
| `low` | Can wait, nice-to-have |
| `unknown` | Priority not yet assessed |

---

## Duration Format

The `duration` field accepts flexible input:

| Input | Parsed As | `duration_minutes` |
|-------|-----------|-------------------|
| `1.5h` | 1.5 hours | `90` |
| `90m` | 90 minutes | `90` |
| `2h30m` | 2 hours 30 minutes | `150` |
| `2h` | 2 hours | `120` |
| `30m` | 30 minutes | `30` |

---

## File Naming Convention

| File | Pattern | Example |
|------|---------|---------|
| Monthly worklog | `worklog-YYYY-MM.jsonl` | `worklog-2025-07.jsonl` |
| Status index | `index-status.jsonl` | (always the same name) |
| Configuration | `config.json` | (always the same name) |

---

## Environment Variables

| Variable | Format | Default | Required |
|----------|--------|---------|----------|
| `ASSISTANT_DB_PATH` | Absolute directory path | — | **Yes** |
| `ASSISTANT_TIMEZONE` | IANA timezone string | `Asia/Hong_Kong` | No |
