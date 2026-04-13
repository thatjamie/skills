# Work Assistant

A file-based daily work logging CLI tool. Track work entries with content, type, duration, status, and priority. All data is stored as JSONL files — no database server needed.

Works on **macOS**, **Linux**, and **Windows**.

---

## Quick Start

```bash
# 1. Initialize the database
python3 scripts/worklog.py setup --path ~/.worklog-db

# 2. Add your first entry
python3 scripts/worklog.py add --content "Team standup meeting" --type meeting --duration 30m

# 3. View today's entries
python3 scripts/worklog.py today

# 4. Install globally (optional)
python3 scripts/worklog.py install
```

After `install`, you can use `worklog` or `wl` from anywhere:

```bash
worklog add --content "Code review" --duration 1h --type development
wl today
```

---

## Environment Variables

| Variable | Purpose | Required |
|----------|---------|----------|
| `ASSISTANT_DB_PATH` | Root directory for all data files | Yes (except for `setup`) |
| `ASSISTANT_TIMEZONE` | IANA timezone for timestamps | No (default: `Asia/Hong_Kong`) |

Set `ASSISTANT_DB_PATH` in your shell profile:

**macOS / Linux:**
```bash
export ASSISTANT_DB_PATH="~/.worklog-db"
```

**Windows (PowerShell):**
```powershell
[Environment]::SetEnvironmentVariable("ASSISTANT_DB_PATH", "$env:USERPROFILE\.worklog-db", "User")
```

**Windows (CMD):**
```cmd
setx ASSISTANT_DB_PATH "%USERPROFILE%\.worklog-db"
```

---

## Commands

### `setup` — Initialize Database

```bash
worklog setup [--path DIR]
```

Creates the data directory, `config.json`, and empty `index-status.jsonl`. If `--path` is omitted and `ASSISTANT_DB_PATH` is not set, it will prompt you for a path.

---

### `add` — Add a Work Entry

```bash
# Full flags
worklog add --content "Implement auth module" --type development --duration "2h" --priority high

# Minimal (interactive mode — prompts for each field)
worklog add

# Backfill a past date
worklog add --content "Yesterday's meeting" --date 2025-07-09 --duration 1h --type meeting

# Use 'today' or 'yesterday' keywords
worklog add --content "Retro meeting" --date yesterday --duration 1h
```

| Flag | Description | Default |
|------|-------------|---------|
| `--content` | Work description | Required (or interactive) |
| `--date` | Date of work | Today |
| `--type` | Work type | `other` |
| `--duration` | Time spent (e.g., `1.5h`, `90m`, `2h30m`) | — |
| `--status` | Current status | `in-progress` |
| `--priority` | Priority level | `medium` |
| `--tags` | Comma-separated tags | — |
| `--note` | Additional notes | — |

**Interactive Mode:** Running `worklog add` with no flags enters interactive mode where you're prompted for each field.

---

### `update` — Update an Entry

```bash
# By ID
worklog update --id a1b2c3d4 --status done

# By fuzzy content match
worklog update --match "auth module" --duration "3h"
```

---

### `done` — Mark as Done

```bash
worklog done --id a1b2c3d4
worklog done --match "auth module"
```

Shorthand for `update --status done`.

---

### `today` — List Today's Entries

```bash
worklog today
```

Shorthand for `list --date today`.

---

### `list` — List Entries by Date

```bash
# Single date
worklog list --date 2025-07-10

# Date range
worklog list --from 2025-07-07 --to 2025-07-10

# With table output
worklog list --date today --format table
```

| Flag | Description |
|------|-------------|
| `--date` | Single date (YYYY-MM-DD, `today`, `yesterday`) |
| `--from` / `--to` | Date range |
| `--format` | `json` (default) or `table` |

---

### `list-pending` — Show Pending Items

```bash
worklog list-pending
worklog list-pending --sort-by priority --format table
```

| Flag | Description |
|------|-------------|
| `--sort-by` | `date` (default) or `priority` |
| `--format` | `json` (default) or `table` |

---

### `daily-review` — Day Summary

```bash
worklog daily-review
worklog daily-review --date 2025-07-10 --format table
```

Shows all entries for the day grouped by type, total duration, and pending items carried over from previous days.

---

### `weekly-review` — Week Summary

```bash
worklog weekly-review
worklog weekly-review --format table
```

Shows daily totals, breakdown by type/status/priority, and pending items rolling into next week. Week is Monday–Sunday.

---

### `summary` — Custom Period Summary

```bash
worklog summary --from 2025-07-01 --to 2025-07-31 --format table
```

Aggregates total duration by type, status, and priority for any date range.

---

### `config-show` — View Configuration

```bash
worklog config-show
```

---

### `config-add` — Extend Enums

```bash
worklog config-add --field statuses --value "blocked"
worklog config-add --field types --value "design"
```

---

### `install` — Global Install

```bash
worklog install
```

Installs the `worklog` command to your PATH:

- **macOS / Linux**: Symlinks to `~/.local/bin/worklog`
- **Windows**: Creates `worklog.bat` wrapper in `%USERPROFILE%\bin\`

After installing, use `worklog` or `wl` from any terminal.

---

## Output Format

All list and review commands support `--format json` (default) and `--format table`:

**JSON:**
```json
{
  "success": true,
  "count": 2,
  "entries": [...]
}
```

**Table:**
```
┌──────────┬────────────┬──────┬──────────────┬──────────┬──────────┬──────────────────────────────┐
│ ID       │ Date       │ Type │ Status       │ Priority │ Duration │ Content                      │
├──────────┼────────────┼──────┼──────────────┼──────────┼──────────┼──────────────────────────────┤
│ a7ebd97f │ 2026-04-12 │ meet │ in-progress  │ high     │ 1h 30m   │ Test meeting                  │
└──────────┴────────────┴──────┴──────────────┴──────────┴──────────┴──────────────────────────────┘
```

On Windows, tables use ASCII characters (`+`, `-`, `|`) instead of Unicode box-drawing for compatibility.

---

## Shell Completion

### Bash

```bash
echo "source ~/.bamboo/skills/work-assistant/scripts/completion/wl-completion.bash" >> ~/.bashrc
source ~/.bashrc
```

### Zsh

```bash
echo "source ~/.bamboo/skills/work-assistant/scripts/completion/wl-completion.zsh" >> ~/.zshrc
source ~/.zshrc
```

Or add to `fpath` for native zsh completion:
```bash
echo "fpath=(~/.bamboo/skills/work-assistant/scripts/completion \$fpath)" >> ~/.zshrc
echo "autoload -U compinit && compinit" >> ~/.zshrc
```

### PowerShell (Windows)

```powershell
Add-Content $PROFILE ". ~/.bamboo/skills/work-assistant/scripts/completion/wl-completion.ps1"
```

After setup, press `Tab` to complete commands, flags, and enum values.

---

## Data Storage

```
$ASSISTANT_DB_PATH/
├── config.json             ← Enum configuration
├── index-status.jsonl      ← Pending tasks index
├── worklog-2025-07.jsonl   ← Monthly work entries
├── worklog-2025-08.jsonl
└── ...
```

All data is plain JSON/JSONL — easy to back up, version control, or query with other tools.

---

## Enum Values

### Types
`development` · `meeting` · `document` · `analysis` · `communication` · `support` · `test` · `other`

### Statuses
`in-analysis` · `in-progress` · `done`

### Priorities
`low` · `medium` (default) · `high` · `unknown`

Extend any enum with `config-add`.

---

## Duration Formats

| Input | Meaning |
|-------|---------|
| `1.5h` | 1 hour 30 minutes |
| `90m` | 90 minutes |
| `2h30m` | 2 hours 30 minutes |
| `2h` | 2 hours |
| `30m` | 30 minutes |

---

## Typical Workflow

1. **Morning** → `worklog list-pending` — see what's on your plate
2. **Throughout the day** → `worklog add` — log work as you go
3. **End of day** → `worklog daily-review --format table` — wrap up
4. **End of week** → `worklog weekly-review --format table` — week summary

---

## Windows Notes

- The script uses `pathlib.Path` throughout — no hardcoded forward slashes
- Symlinks are not used on Windows; `install` creates a `.bat` wrapper instead
- Table output uses ASCII characters for older terminal compatibility
- `zoneinfo` is built-in on Python 3.9+ (required); on older Python, timestamps fall back to UTC
- Set `ASSISTANT_DB_PATH` via `setx` or PowerShell as shown above

---

## Requirements

- Python 3.9+ (for `zoneinfo` support)
- No external dependencies

---

## License

Part of the Bamboo Skills ecosystem.
