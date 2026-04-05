---
name: work-assistant
description: >
  Daily work logging and tracking assistant. Record work entries with content, type, duration, status, and priority.
  Supports querying pending tasks, daily/weekly reviews, and time summaries. Trigger when the user mentions
  logging work, checking work items, reviewing work, tracking tasks, managing work entries, or anything related
  to their daily work journal. This includes phrases like "log work", "record my work", "add a work entry",
  "what's pending", "show my tasks", "daily review", "weekly review", "work summary", "mark done", "update task",
  "check today's work", "list unfinished work", "pending items", "time spent on", "how much time did I spend",
  "backlog", "to-do", "todo list", "task tracking", "work tracker", "工作记录", "待办", "日志", or when the user
  wants to track, review, summarize, or manage their daily work activities and time allocation.
---

# Work Assistant

A file-based daily work logging system. All data is stored as JSONL files under the path specified by
the `ASSISTANT_DB_PATH` environment variable.

## Architecture

```
$ASSISTANT_DB_PATH/
├── config.json             ← Enum configuration (extensible)
├── index-status.jsonl      ← Pending tasks index (one JSON per line)
├── worklog-2025-01.jsonl   ← Monthly work entries
├── worklog-2025-02.jsonl
└── ...
```

Read `references/data-model.md` for the full data model, field definitions, and enum values.

## Environment Variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `ASSISTANT_DB_PATH` | Data storage root directory | **Required** |
| `ASSISTANT_TIMEZONE` | IANA timezone for timestamps | `Asia/Hong_Kong` |

If `ASSISTANT_DB_PATH` is not set, ask the user to configure it before proceeding.

## Core Script

Use the bundled script `scripts/worklog.py` for all file operations. It handles ID generation, file naming,
index management, and data validation. This avoids ad-hoc file manipulation and ensures consistency.

Run it with:
```bash
python3 <skill-dir>/scripts/worklog.py <command> [options]
```

Where `<skill-dir>` is the directory containing this SKILL.md file (use the skill's installed path).

## Commands Reference

### 1. Add Entry

```bash
python3 <skill-dir>/scripts/worklog.py add \
  --date 2025-07-10 \
  --content "Implement user authentication module" \
  --type development \
  --duration "1.5h" \
  --status in-progress \
  --priority high \
  --tags "backend,auth" \
  --note "Started with JWT approach"
```

- `--date` defaults to today if omitted.
- `--priority` defaults to `medium` if omitted.
- `--status` defaults to `in-progress` if omitted.
- `--duration` accepts formats like `1.5h`, `90m`, `2h30m`. The script auto-calculates `duration_minutes`.
- `--tags` is comma-separated, optional.
- `--note` is optional.
- The script auto-generates `id`, `created_at`, `updated_at`.
- After adding, the script also updates `index-status.jsonl` if status is not `done`.

When the user says something like "log work" or "I just spent 2 hours on coding", extract the fields from
context and call this command. If some fields are missing (like type or date), infer from context or ask the user.

### 2. Update Entry

```bash
# Update by ID
python3 <skill-dir>/scripts/worklog.py update \
  --id a1b2c3d4 \
  --status done \
  --duration "0.5h"

# Update by fuzzy content match
python3 <skill-dir>/scripts/worklog.py update \
  --match "authentication" \
  --status in-analysis
```

- At least one of `--id` or `--match` is required. If `--match` is used and multiple entries match, show
  the matches and ask the user to clarify.
- Only the fields provided will be updated. `updated_at` is always refreshed.
- If status changes to/from a non-done value, the index is updated accordingly.

### 3. List Pending

```bash
python3 <skill-dir>/scripts/worklog.py list-pending \
  --sort-by date
```

- `--sort-by` accepts `date` (default, ascending) or `priority` (high → medium → low → unknown).
- Reads from `index-status.jsonl` for fast lookup.

### 4. List by Date

```bash
# Single date
python3 <skill-dir>/scripts/worklog.py list --date 2025-07-10

# Date range
python3 <skill-dir>/scripts/worklog.py list --from 2025-07-07 --to 2025-07-10
```

### 5. Mark Done

```bash
python3 <skill-dir>/scripts/worklog.py done --id a1b2c3d4
python3 <skill-dir>/scripts/worklog.py done --match "authentication"
```

Shorthand for `update --status done`. Removes the entry from the pending index.

### 6. Daily Review

```bash
python3 <skill-dir>/scripts/worklog.py daily-review --date 2025-07-10
```

- `--date` defaults to today.
- Outputs all entries for the day, grouped by type, with total duration.
- Shows pending items carried over from previous days (from index).

### 7. Weekly Review

```bash
python3 <skill-dir>/scripts/worklog.py weekly-review --date 2025-07-10
```

- `--date` defaults to today; the script calculates the containing week (Monday–Sunday).
- Outputs:
  - Total hours worked per day (bar chart in text)
  - Breakdown by type (hours + percentage)
  - Status distribution (how many done vs in-progress vs in-analysis)
  - Top priorities handled
  - Pending items rolling into next week

### 8. Summary

```bash
python3 <skill-dir>/scripts/worklog.py summary --from 2025-07-01 --to 2025-07-10
```

- Aggregates total duration by type, status, and priority for the given date range.
- Useful for monthly or custom-period reporting.

## Config Management

### Show current config

```bash
python3 <skill-dir>/scripts/worklog.py config-show
```

### Add an enum value

```bash
python3 <skill-dir>/scripts/worklog.py config-add --field statuses --value "blocked"
python3 <skill-dir>/scripts/worklog.py config-add --field types --value "design"
```

This updates `config.json`. Existing entries are not affected.

## Workflow Tips

The typical daily workflow is:

1. **Morning**: User asks "show pending work" or "what's on my plate" → run `list-pending`
2. **Throughout the day**: User says "log 2h on API development" or "spent 30m in a meeting" → run `add`
   or `update` if it's a continuation of an existing entry
3. **End of day**: User says "daily review" or "wrap up for today" → run `daily-review`, prompt them
   to update any `in-progress` items
4. **End of week**: User says "weekly review" → run `weekly-review`

When the user provides a backfilled entry (e.g., "I forgot to log yesterday's work on X"), set `--date`
to the actual work date. The `created_at` timestamp will still reflect when the entry was actually recorded.

## Output Formatting

When presenting results to the user:
- Use clean tables for listings and reviews.
- For time displays, show both hours and minutes (e.g., "1h 30m" instead of raw "90m").
- Highlight overdue items (pending items from more than 3 days ago) with a ⚠️ marker.
- Keep the tone concise and professional — this is a productivity tool, not a chatbot.

## Error Handling

- If `ASSISTANT_DB_PATH` is not set, tell the user to set it and stop.
- If a command fails (e.g., entry not found by ID), show the error from the script and suggest alternatives.
- If `config.json` doesn't exist, the script creates it with defaults on first run.
