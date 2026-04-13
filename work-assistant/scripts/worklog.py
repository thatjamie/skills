#!/usr/bin/env python3
"""
Work logging assistant - file-based work entry management.

All data is stored under ASSISTANT_DB_PATH as JSONL files.
Can be used directly via CLI or as an AI assistant skill.
"""

import argparse
import json
import os
import platform
import re
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import uuid

# Default timezone
DEFAULT_TIMEZONE = "Asia/Hong_Kong"

# Default config (used when config.json doesn't exist)
DEFAULT_CONFIG = {
    "statuses": ["in-analysis", "in-progress", "done"],
    "types": ["development", "meeting", "document", "analysis", "communication", "support", "test", "other"],
    "priorities": ["low", "medium", "high", "unknown"],
    "default_priority": "medium"
}

# --- Platform detection ---
IS_WINDOWS = sys.platform == "win32"

# --- Unicode / ASCII fallback for table borders ---
if IS_WINDOWS:
    # Older Windows terminals may not render unicode box chars well
    TBL = {
        "tl": "+", "tr": "+", "bl": "+", "br": "+",
        "h": "-", "v": "|", "t": "+", "l": "+",
        "r": "+", "b": "+", "sep": "+"
    }
else:
    TBL = {
        "tl": "┌", "tr": "┐", "bl": "└", "br": "┘",
        "h": "─", "v": "│", "t": "┬", "l": "├",
        "r": "┤", "b": "┴", "sep": "┼"
    }


# --- Helpers ---

def get_db_path() -> Path:
    """Get the database path from environment variable."""
    db_path = os.environ.get("ASSISTANT_DB_PATH")
    if not db_path:
        print("Error: ASSISTANT_DB_PATH environment variable is not set.", file=sys.stderr)
        print("Hint: run 'worklog setup' to initialize your database.", file=sys.stderr)
        sys.exit(1)
    # Expand ~ and shell variables like $HOME / %USERPROFILE%
    db_path = os.path.expanduser(db_path)
    db_path = os.path.expandvars(db_path)
    return Path(db_path)


def get_timezone() -> str:
    """Get the timezone from environment variable or default."""
    return os.environ.get("ASSISTANT_TIMEZONE", DEFAULT_TIMEZONE)


def get_config_path(db_path: Path) -> Path:
    """Get the config file path."""
    return db_path / "config.json"


def load_config(db_path: Path) -> dict:
    """Load config from file, creating default if not exists."""
    config_path = get_config_path(db_path)
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        # Create default config
        db_path.mkdir(parents=True, exist_ok=True)
        save_config(db_path, DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()


def save_config(db_path: Path, config: dict):
    """Save config to file."""
    config_path = get_config_path(db_path)
    db_path.mkdir(parents=True, exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def get_index_path(db_path: Path) -> Path:
    """Get the status index file path."""
    return db_path / "index-status.jsonl"


def get_worklog_path(db_path: Path, date_str: str) -> Path:
    """Get the worklog file path for a given date (YYYY-MM-DD format)."""
    # Extract year-month from date
    year_month = "-".join(date_str.split("-")[:2])
    return db_path / f"worklog-{year_month}.jsonl"


def generate_id() -> str:
    """Generate an 8-character short ID."""
    return uuid.uuid4().hex[:8]


def get_current_timestamp() -> str:
    """Get current timestamp in ISO 8601 format with timezone."""
    tz = get_timezone()
    now = datetime.now()
    # Try zoneinfo (Python 3.9+), fallback to UTC
    try:
        from zoneinfo import ZoneInfo
        tzinfo = ZoneInfo(tz)
        now = datetime.now(tzinfo)
        offset = now.strftime("%z")
        # Format offset as +HH:MM
        offset_formatted = f"{offset[:3]}:{offset[3:]}"
        return now.strftime(f"%Y-%m-%dT%H:%M:%S{offset_formatted}")
    except Exception:
        # Fallback: use UTC
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S+00:00")


def parse_duration(duration_str: str) -> tuple[str, int]:
    """
    Parse duration string and return (original, minutes).
    Supports formats: 1.5h, 90m, 2h30m
    """
    duration_str = duration_str.strip().lower()
    total_minutes = 0

    # Check for combined format like 2h30m
    match = re.match(r'^(\d+(?:\.\d+)?)h(\d+)m?$', duration_str)
    if match:
        hours = float(match.group(1))
        minutes = int(match.group(2))
        total_minutes = int(hours * 60) + minutes
        return duration_str, total_minutes

    # Check for hours only
    match = re.match(r'^(\d+(?:\.\d+)?)h?$', duration_str)
    if match:
        hours = float(match.group(1))
        total_minutes = int(hours * 60)
        return duration_str, total_minutes

    # Check for minutes only
    match = re.match(r'^(\d+)m$', duration_str)
    if match:
        total_minutes = int(match.group(1))
        return duration_str, total_minutes

    # Try to parse as just a number (assume hours)
    try:
        hours = float(duration_str)
        total_minutes = int(hours * 60)
        return f"{hours}h", total_minutes
    except ValueError:
        raise ValueError(f"Invalid duration format: {duration_str}. Use formats like 1.5h, 90m, or 2h30m")


def format_duration(minutes: int) -> str:
    """Format minutes as human-readable duration (e.g., '1h 30m')."""
    hours = minutes // 60
    mins = minutes % 60
    if hours and mins:
        return f"{hours}h {mins}m"
    elif hours:
        return f"{hours}h"
    else:
        return f"{mins}m"


def read_index(db_path: Path) -> list[dict]:
    """Read the status index file."""
    index_path = get_index_path(db_path)
    if not index_path.exists():
        return []

    entries = []
    with open(index_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def write_index(db_path: Path, entries: list[dict]):
    """Write entries to the status index file."""
    index_path = get_index_path(db_path)
    db_path.mkdir(parents=True, exist_ok=True)
    with open(index_path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def add_to_index(db_path: Path, entry: dict):
    """Add an entry to the status index if status is not 'done'."""
    if entry.get("status") == "done":
        return

    index_entry = {
        "id": entry["id"],
        "status": entry["status"],
        "priority": entry.get("priority", "medium"),
        "date": entry["date"],
        "content": entry["content"],
        "file": f"worklog-{'-'.join(entry['date'].split('-')[:2])}.jsonl"
    }

    entries = read_index(db_path)
    # Remove existing entry with same id if any
    entries = [e for e in entries if e.get("id") != entry["id"]]
    entries.append(index_entry)
    write_index(db_path, entries)


def remove_from_index(db_path: Path, entry_id: str):
    """Remove an entry from the status index."""
    entries = read_index(db_path)
    entries = [e for e in entries if e.get("id") != entry_id]
    write_index(db_path, entries)


def update_in_index(db_path: Path, entry: dict):
    """Update an entry in the status index."""
    remove_from_index(db_path, entry["id"])
    add_to_index(db_path, entry)


def read_worklog_entries(db_path: Path, year_month: str) -> list[dict]:
    """Read entries from a specific month's worklog file."""
    worklog_path = db_path / f"worklog-{year_month}.jsonl"
    if not worklog_path.exists():
        return []

    entries = []
    with open(worklog_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def write_worklog_entries(db_path: Path, year_month: str, entries: list[dict]):
    """Write entries to a specific month's worklog file."""
    worklog_path = db_path / f"worklog-{year_month}.jsonl"
    db_path.mkdir(parents=True, exist_ok=True)
    with open(worklog_path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_entry_by_id(db_path: Path, entry_id: str) -> Optional[dict]:
    """Find an entry by ID across all worklog files."""
    # First check the index for the file hint
    index_entries = read_index(db_path)
    for ie in index_entries:
        if ie.get("id") == entry_id:
            year_month = ie["file"].replace("worklog-", "").replace(".jsonl", "")
            entries = read_worklog_entries(db_path, year_month)
            for entry in entries:
                if entry.get("id") == entry_id:
                    return entry

    # If not in index, scan all files (for done entries)
    for worklog_file in sorted(db_path.glob("worklog-*.jsonl")):
        entries = read_worklog_entries(db_path, worklog_file.stem.replace("worklog-", ""))
        for entry in entries:
            if entry.get("id") == entry_id:
                return entry

    return None


def find_entries_by_match(db_path: Path, keyword: str) -> list[dict]:
    """Find entries matching a keyword in content (case-insensitive)."""
    matches = []
    keyword_lower = keyword.lower()

    for worklog_file in sorted(db_path.glob("worklog-*.jsonl")):
        year_month = worklog_file.stem.replace("worklog-", "")
        entries = read_worklog_entries(db_path, year_month)
        for entry in entries:
            if keyword_lower in entry.get("content", "").lower():
                matches.append(entry)

    return matches


def is_overdue(entry_date: str, today: Optional[str] = None) -> bool:
    """Check if an entry is overdue (more than 3 days old and still pending)."""
    if today is None:
        today = datetime.now().strftime("%Y-%m-%d")
    try:
        d_entry = datetime.strptime(entry_date, "%Y-%m-%d")
        d_today = datetime.strptime(today, "%Y-%m-%d")
        return (d_today - d_entry).days > 3
    except ValueError:
        return False


def resolve_date(date_str: str) -> str:
    """Resolve date string: 'today', 'yesterday', or YYYY-MM-DD."""
    if date_str.lower() == "today":
        return datetime.now().strftime("%Y-%m-%d")
    elif date_str.lower() == "yesterday":
        return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    return date_str  # assume YYYY-MM-DD


# ============================================================
# Table rendering helpers
# ============================================================

def _table_line(widths: list[int]) -> str:
    """Build a horizontal separator line."""
    parts = [TBL["tl"]]
    for i, w in enumerate(widths):
        if i > 0:
            parts.append(TBL["sep"])
        else:
            parts.append(TBL["h"] * w)
        if i < len(widths) - 1:
            # inner top-tee handled in row rendering
            pass
    parts.append(TBL["tr"])
    # Simpler approach: just dashes between corners
    inner = TBL["h"].join(TBL["h"] * w for w in widths)
    return TBL["tl"] + inner + TBL["tr"]


def _row_line(widths: list[int], cells: list[str]) -> str:
    """Build a single row with cell values."""
    parts = []
    for i, (w, cell) in enumerate(zip(widths, cells)):
        parts.append(f" {cell:<{w}} ")
    return TBL["v"] + TBL["v"].join(parts) + TBL["v"]


def _separator_line(widths: list[int]) -> str:
    """Build a separator between header and body."""
    inner = "─".join("─" * w for w in widths)
    return "├" + inner + "┤"


def render_table(headers: list[str], rows: list[list[str]], widths: Optional[list[int]] = None) -> str:
    """
    Render a table with Unicode borders (ASCII fallback on Windows).
    Auto-calculates column widths if not provided.
    """
    if widths is None:
        widths = []
        for i, h in enumerate(headers):
            max_w = len(h)
            for row in rows:
                if i < len(row):
                    max_w = max(max_w, len(str(row[i])))
            widths.append(max_w + 2)  # padding

    # Build lines
    lines = []
    # Top border
    lines.append(TBL["tl"] + TBL["h"].join(TBL["h"] * w for w in widths) + TBL["tr"])
    # Header row
    lines.append(TBL["v"] + TBL["v"].join(f" {h:<{w}} " for h, w in zip(headers, widths)) + TBL["v"])
    # Separator
    inner_sep = TBL["h"].join(TBL["h"] * w for w in widths)
    lines.append(TBL["l"] + inner_sep + TBL["r"])
    # Data rows
    for row in rows:
        cells = [str(c) for c in row]
        # Pad with empty strings if row is short
        cells.extend([""] * (len(widths) - len(cells)))
        lines.append(TBL["v"] + TBL["v"].join(f" {c:<{w}} " for c, w in zip(cells, widths)) + TBL["v"])
    # Bottom border
    lines.append(TBL["bl"] + TBL["h"].join(TBL["h"] * w for w in widths) + TBL["br"])
    return "\n".join(lines)


def _output(format_mode: str, json_data: dict, headers: list[str], rows: list[list[str]]):
    """Print output in the requested format."""
    if format_mode == "table":
        print(render_table(headers, rows))
    else:
        print(json.dumps(json_data, ensure_ascii=False, indent=2))


# ============================================================
# Table formatters for review commands
# ============================================================

def format_table_daily_review(entries: list[dict], pending: list[dict], date: str) -> str:
    """Format daily review as a table."""
    lines = []
    lines.append(f"Daily Review: {date}")
    lines.append("=" * 50)

    if entries:
        # Group by type
        by_type = {}
        for e in entries:
            t = e.get("type", "other")
            by_type.setdefault(t, []).append(e)

        for typ, type_entries in by_type.items():
            lines.append(f"\n  Type: {typ}")
            headers = ["ID", "Status", "Priority", "Duration", "Content"]
            rows = []
            for e in type_entries:
                overdue_mark = "⚠️ " if is_overdue(e["date"]) and e["status"] != "done" else ""
                rows.append([
                    e["id"],
                    e["status"],
                    e.get("priority", ""),
                    format_duration(e.get("duration_minutes", 0)),
                    overdue_mark + e["content"][:60]
                ])
            lines.append(render_table(headers, rows))

        total = sum(e.get("duration_minutes", 0) for e in entries)
        lines.append(f"\n  Total: {format_duration(total)} ({len(entries)} entries)")
    else:
        lines.append("  No entries for this day.")

    if pending:
        lines.append(f"\n  Pending from previous days:")
        headers = ["ID", "Date", "Priority", "Content"]
        rows = []
        for p in pending:
            overdue_mark = "⚠️ " if is_overdue(p.get("date", "")) else ""
            rows.append([p["id"], p.get("date", ""), p.get("priority", ""), overdue_mark + p.get("content", "")[:60]])
        lines.append(render_table(headers, rows))

    return "\n".join(lines)


def format_table_weekly_review(result: dict) -> str:
    """Format weekly review as a table."""
    lines = []
    lines.append(f"Weekly Review: {result['week_start']} to {result['week_end']}")
    lines.append("=" * 50)

    # Daily totals
    lines.append("\n  Daily Hours:")
    headers = ["Day", "Duration"]
    rows = []
    for day, dur in result["daily_totals"].items():
        rows.append([day, dur])
    lines.append(render_table(headers, rows))

    # By type
    lines.append(f"\n  Total: {result['total_duration_formatted']} ({result['total_entries']} entries)")
    lines.append("\n  By Type:")
    headers = ["Type", "Count", "Duration"]
    rows = []
    for t, v in result["by_type"].items():
        rows.append([t, str(v["count"]), v["duration"]])
    lines.append(render_table(headers, rows))

    # By status
    lines.append("\n  By Status:")
    headers = ["Status", "Count"]
    rows = [[s, str(c)] for s, c in result["by_status"].items()]
    lines.append(render_table(headers, rows))

    # Pending rolling
    if result["pending_rolling"]:
        lines.append("\n  Pending rolling into next week:")
        headers = ["ID", "Date", "Priority", "Content"]
        rows = []
        for p in result["pending_rolling"]:
            rows.append([p["id"], p.get("date", ""), p.get("priority", ""), p.get("content", "")[:50]])
        lines.append(render_table(headers, rows))

    return "\n".join(lines)


def format_table_summary(result: dict) -> str:
    """Format summary as a table."""
    lines = []
    lines.append(f"Summary: {result['from']} to {result['to']}")
    lines.append("=" * 50)
    lines.append(f"\n  Total: {result['total_duration_formatted']} ({result['total_entries']} entries)")

    if result["by_type"]:
        lines.append("\n  By Type:")
        headers = ["Type", "Count", "Duration"]
        rows = [[t, str(v["count"]), v["duration"]] for t, v in result["by_type"].items()]
        lines.append(render_table(headers, rows))

    if result["by_status"]:
        lines.append("\n  By Status:")
        headers = ["Status", "Count"]
        rows = [[s, str(c)] for s, c in result["by_status"].items()]
        lines.append(render_table(headers, rows))

    if result["by_priority"]:
        lines.append("\n  By Priority:")
        headers = ["Priority", "Count"]
        rows = [[p, str(c)] for p, c in result["by_priority"].items()]
        lines.append(render_table(headers, rows))

    return "\n".join(lines)


# === Commands ===

def cmd_setup(args):
    """Initialize the database directory, config, and index."""
    # Determine the target path
    db_path_str = args.path or os.environ.get("ASSISTANT_DB_PATH")
    if not db_path_str:
        # Prompt for path
        default_path = str(Path.home() / ".bamboo" / "worklog-db")
        print(f"No ASSISTANT_DB_PATH set.")
        user_input = input(f"Database path (default: {default_path}): ").strip()
        db_path_str = user_input if user_input else default_path

    db_path_str = os.path.expanduser(db_path_str)
    db_path_str = os.path.expandvars(db_path_str)
    db_path = Path(db_path_str)

    # Create directory
    db_path.mkdir(parents=True, exist_ok=True)

    # Create config if not exists
    config_path = db_path / "config.json"
    if not config_path.exists():
        save_config(db_path, DEFAULT_CONFIG)
        print(f"  Created: {config_path}")
    else:
        print(f"  Config already exists: {config_path}")

    # Create empty index if not exists
    index_path = db_path / "index-status.jsonl"
    if not index_path.exists():
        index_path.touch()
        print(f"  Created: {index_path}")
    else:
        print(f"  Index already exists: {index_path}")

    # Check if env var is set
    env_set = "ASSISTANT_DB_PATH" in os.environ
    if not env_set:
        print(f"\n  Note: ASSISTANT_DB_PATH is not set in your environment.")
        print(f"  Add this to your shell profile to persist:")

        if IS_WINDOWS:
            print(f'    setx ASSISTANT_DB_PATH "{db_path}"')
            print(f"  Or in PowerShell:")
            print(f'    [Environment]::SetEnvironmentVariable("ASSISTANT_DB_PATH", "{db_path}", "User")')
        else:
            # Detect shell profile
            shell = os.environ.get("SHELL", "/bin/bash")
            profile = "~/.zshrc" if "zsh" in shell else "~/.bashrc"
            print(f'    echo \'export ASSISTANT_DB_PATH="{db_path}\' >> {profile}')

    print(f"\n  Database initialized: {db_path}")
    print(f"  Ready to use! Try: worklog add --content 'My first entry' --duration 1h")


def cmd_today(args):
    """List entries for today (shorthand for list --date today)."""
    today = datetime.now().strftime("%Y-%m-%d")
    # Build args-compatible namespace
    fake_args = argparse.Namespace(date=today, from_date=None, to_date=None, format="json")
    cmd_list(fake_args)


def cmd_add(args):
    """Add a new work entry. Enters interactive mode if no flags given."""
    # Check for interactive mode: no content and no other flags
    is_interactive = not args.content and not any([
        args.type, args.duration, args.status, args.priority, args.tags, args.note
    ])

    if is_interactive:
        _interactive_add(args)
        return

    db_path = get_db_path()
    config = load_config(db_path)

    # Validate type and status if provided
    if args.type and args.type not in config["types"]:
        print(f"Error: Invalid type '{args.type}'. Valid types: {', '.join(config['types'])}", file=sys.stderr)
        sys.exit(1)

    if args.status and args.status not in config["statuses"]:
        print(f"Error: Invalid status '{args.status}'. Valid statuses: {', '.join(config['statuses'])}", file=sys.stderr)
        sys.exit(1)

    if args.priority and args.priority not in config["priorities"]:
        print(f"Error: Invalid priority '{args.priority}'. Valid priorities: {', '.join(config['priorities'])}", file=sys.stderr)
        sys.exit(1)

    # Parse duration
    duration_str, duration_minutes = parse_duration(args.duration) if args.duration else ("", 0)

    # Get today's date if not specified
    date = args.date or datetime.now().strftime("%Y-%m-%d")
    # Support 'today' and 'yesterday' keywords
    date = resolve_date(date)

    # Create entry
    entry = {
        "id": generate_id(),
        "date": date,
        "content": args.content,
        "type": args.type or "other",
        "duration": duration_str,
        "duration_minutes": duration_minutes,
        "status": args.status or "in-progress",
        "priority": args.priority or config.get("default_priority", "medium"),
        "created_at": get_current_timestamp(),
        "updated_at": get_current_timestamp(),
        "tags": [t.strip() for t in args.tags.split(",")] if args.tags else [],
        "note": args.note or ""
    }

    # Write to worklog
    year_month = "-".join(date.split("-")[:2])
    entries = read_worklog_entries(db_path, year_month)
    entries.append(entry)
    write_worklog_entries(db_path, year_month, entries)

    # Update index if not done
    if entry["status"] != "done":
        add_to_index(db_path, entry)

    # Output
    print(json.dumps({
        "success": True,
        "action": "added",
        "entry": entry
    }, ensure_ascii=False, indent=2))


def _interactive_add(args):
    """Interactive mode: prompt user for each field."""
    db_path = get_db_path()
    config = load_config(db_path)

    print("=== Interactive Work Entry ===")
    print(f"(Press Enter for defaults shown in brackets)\n")

    # Content (required)
    content = input("Content: ").strip()
    while not content:
        print("Content is required.")
        content = input("Content: ").strip()

    # Type
    types_str = ", ".join(config["types"])
    type_val = input(f"Type [{types_str}] (default: other): ").strip().lower()
    if not type_val:
        type_val = "other"
    elif type_val not in config["types"]:
        print(f"Warning: '{type_val}' not in known types. Using anyway.")

    # Duration
    duration_val = input("Duration (e.g., 1.5h, 90m, 2h30m) (default: none): ").strip()
    duration_str, duration_minutes = ("", 0)
    if duration_val:
        try:
            duration_str, duration_minutes = parse_duration(duration_val)
        except ValueError as e:
            print(f"Warning: {e}. Setting duration to 0.")
            duration_str, duration_minutes = ("", 0)

    # Status
    statuses_str = ", ".join(config["statuses"])
    status_val = input(f"Status [{statuses_str}] (default: in-progress): ").strip().lower()
    if not status_val:
        status_val = "in-progress"

    # Priority
    priorities_str = ", ".join(config["priorities"])
    priority_val = input(f"Priority [{priorities_str}] (default: medium): ").strip().lower()
    if not priority_val:
        priority_val = config.get("default_priority", "medium")

    # Tags
    tags_val = input("Tags (comma-separated, default: none): ").strip()
    tags = [t.strip() for t in tags_val.split(",")] if tags_val else []

    # Note
    note_val = input("Note (default: none): ").strip()

    # Get date
    date = datetime.now().strftime("%Y-%m-%d")

    # Create entry
    entry = {
        "id": generate_id(),
        "date": date,
        "content": content,
        "type": type_val,
        "duration": duration_str,
        "duration_minutes": duration_minutes,
        "status": status_val,
        "priority": priority_val,
        "created_at": get_current_timestamp(),
        "updated_at": get_current_timestamp(),
        "tags": tags,
        "note": note_val
    }

    # Write to worklog
    year_month = "-".join(date.split("-")[:2])
    entries = read_worklog_entries(db_path, year_month)
    entries.append(entry)
    write_worklog_entries(db_path, year_month, entries)

    # Update index if not done
    if entry["status"] != "done":
        add_to_index(db_path, entry)

    print(f"\nEntry added: [{entry['id']}] {entry['content']} ({format_duration(duration_minutes)})")


def cmd_update(args):
    """Update an existing work entry."""
    db_path = get_db_path()
    config = load_config(db_path)

    # Find the entry
    entry = None
    if args.id:
        entry = read_entry_by_id(db_path, args.id)
        if not entry:
            print(f"Error: Entry not found with ID '{args.id}'", file=sys.stderr)
            sys.exit(1)
    elif args.match:
        matches = find_entries_by_match(db_path, args.match)
        if not matches:
            print(f"Error: No entries found matching '{args.match}'", file=sys.stderr)
            sys.exit(1)
        elif len(matches) > 1:
            print(f"Multiple entries found matching '{args.match}':", file=sys.stderr)
            for m in matches:
                print(f"  - [{m['id']}] {m['date']} | {m['content'][:50]}...", file=sys.stderr)
            print("Please specify --id to update a specific entry.", file=sys.stderr)
            sys.exit(1)
        else:
            entry = matches[0]
    else:
        print("Error: Either --id or --match is required", file=sys.stderr)
        sys.exit(1)

    # Validate new values
    if args.type and args.type not in config["types"]:
        print(f"Error: Invalid type '{args.type}'. Valid types: {', '.join(config['types'])}", file=sys.stderr)
        sys.exit(1)

    if args.status and args.status not in config["statuses"]:
        print(f"Error: Invalid status '{args.status}'. Valid statuses: {', '.join(config['statuses'])}", file=sys.stderr)
        sys.exit(1)

    if args.priority and args.priority not in config["priorities"]:
        print(f"Error: Invalid priority '{args.priority}'. Valid priorities: {', '.join(config['priorities'])}", file=sys.stderr)
        sys.exit(1)

    old_status = entry["status"]

    # Update fields
    if args.content:
        entry["content"] = args.content
    if args.type:
        entry["type"] = args.type
    if args.duration:
        duration_str, duration_minutes = parse_duration(args.duration)
        entry["duration"] = duration_str
        entry["duration_minutes"] = duration_minutes
    if args.status:
        entry["status"] = args.status
    if args.priority:
        entry["priority"] = args.priority
    if args.tags:
        entry["tags"] = [t.strip() for t in args.tags.split(",")]
    if args.note is not None:  # Allow empty string to clear note
        entry["note"] = args.note

    entry["updated_at"] = get_current_timestamp()

    # Write back
    year_month = "-".join(entry["date"].split("-")[:2])
    entries = read_worklog_entries(db_path, year_month)
    for i, e in enumerate(entries):
        if e.get("id") == entry["id"]:
            entries[i] = entry
            break
    write_worklog_entries(db_path, year_month, entries)

    # Update index
    if entry["status"] == "done" and old_status != "done":
        remove_from_index(db_path, entry["id"])
    elif entry["status"] != "done":
        update_in_index(db_path, entry)

    # Output
    print(json.dumps({
        "success": True,
        "action": "updated",
        "entry": entry
    }, ensure_ascii=False, indent=2))


def cmd_list_pending(args):
    """List pending (non-done) entries."""
    db_path = get_db_path()
    entries = read_index(db_path)

    # Sort
    if args.sort_by == "priority":
        priority_order = {"high": 0, "medium": 1, "low": 2, "unknown": 3}
        entries.sort(key=lambda e: priority_order.get(e.get("priority", "medium"), 3))
    else:
        entries.sort(key=lambda e: e.get("date", ""))

    if getattr(args, "format", "json") == "table":
        headers = ["ID", "Date", "Status", "Priority", "Content"]
        rows = []
        for e in entries:
            overdue_mark = "⚠️ " if is_overdue(e.get("date", "")) else ""
            rows.append([
                e["id"],
                e.get("date", ""),
                e["status"],
                e.get("priority", ""),
                overdue_mark + e.get("content", "")[:60]
            ])
        print(render_table(headers, rows))
        return

    print(json.dumps({
        "success": True,
        "action": "list-pending",
        "count": len(entries),
        "entries": entries
    }, ensure_ascii=False, indent=2))


def cmd_list(args):
    """List entries by date or date range."""
    db_path = get_db_path()

    if args.date:
        args.date = resolve_date(args.date)
        year_month = "-".join(args.date.split("-")[:2])
        all_entries = read_worklog_entries(db_path, year_month)
        entries = [e for e in all_entries if e.get("date") == args.date]
    elif args.from_date and args.to_date:
        from datetime import datetime as dt
        start = dt.strptime(args.from_date, "%Y-%m-%d")
        end = dt.strptime(args.to_date, "%Y-%m-%d")
        entries = []
        current = start
        while current <= end:
            year_month = current.strftime("%Y-%m")
            month_entries = read_worklog_entries(db_path, year_month)
            for e in month_entries:
                if args.from_date <= e.get("date", "") <= args.to_date:
                    entries.append(e)
            if current.month == 12:
                current = dt(current.year + 1, 1, 1)
            else:
                current = dt(current.year, current.month + 1, 1)
    else:
        print("Error: Either --date or both --from and --to are required", file=sys.stderr)
        sys.exit(1)

    if getattr(args, "format", "json") == "table":
        headers = ["ID", "Date", "Type", "Status", "Priority", "Duration", "Content"]
        rows = []
        for e in entries:
            overdue_mark = "⚠️ " if is_overdue(e["date"]) and e["status"] != "done" else ""
            rows.append([
                e["id"],
                e["date"],
                e.get("type", ""),
                e["status"],
                e.get("priority", ""),
                format_duration(e.get("duration_minutes", 0)),
                overdue_mark + e["content"][:50]
            ])
        print(render_table(headers, rows))
        return

    print(json.dumps({
        "success": True,
        "action": "list",
        "count": len(entries),
        "entries": entries
    }, ensure_ascii=False, indent=2))


def cmd_done(args):
    """Mark an entry as done."""
    # Convert to update call with status=done
    update_args = argparse.Namespace(
        id=args.id, match=args.match,
        content=None, type=None, duration=None,
        status="done", priority=None, tags=None, note=None
    )
    cmd_update(update_args)


def cmd_daily_review(args):
    """Generate a daily review."""
    db_path = get_db_path()

    date = args.date or datetime.now().strftime("%Y-%m-%d")
    date = resolve_date(date)
    year_month = "-".join(date.split("-")[:2])

    # Get all entries for the date
    all_entries = read_worklog_entries(db_path, year_month)
    entries = [e for e in all_entries if e.get("date") == date]

    # Get pending from index (entries from previous days that aren't done)
    index_entries = read_index(db_path)
    pending = [e for e in index_entries if e.get("date", "") < date]

    # Calculate total
    total_minutes = sum(e.get("duration_minutes", 0) for e in entries)

    # Group by type
    by_type = {}
    for e in entries:
        t = e.get("type", "other")
        if t not in by_type:
            by_type[t] = {"count": 0, "minutes": 0}
        by_type[t]["count"] += 1
        by_type[t]["minutes"] += e.get("duration_minutes", 0)

    format_mode = getattr(args, "format", "json")

    if format_mode == "table":
        print(format_table_daily_review(entries, pending, date))
        return

    print(json.dumps({
        "success": True,
        "action": "daily-review",
        "date": date,
        "entries": entries,
        "pending_from_previous_days": pending,
        "total_duration_minutes": total_minutes,
        "total_duration_formatted": format_duration(total_minutes),
        "by_type": {t: {"count": v["count"], "duration": format_duration(v["minutes"])} for t, v in by_type.items()}
    }, ensure_ascii=False, indent=2))


def cmd_weekly_review(args):
    """Generate a weekly review."""
    db_path = get_db_path()

    date_str = args.date or datetime.now().strftime("%Y-%m-%d")
    date_str = resolve_date(date_str)
    from datetime import datetime as dt
    target_date = dt.strptime(date_str, "%Y-%m-%d")

    # Calculate Monday and Sunday of the containing week
    monday = target_date - timedelta(days=target_date.weekday())
    sunday = monday + timedelta(days=6)

    # Gather entries for the week
    entries = []
    current = monday
    while current <= sunday:
        year_month = current.strftime("%Y-%m")
        month_entries = read_worklog_entries(db_path, year_month)
        for e in month_entries:
            if monday.strftime("%Y-%m-%d") <= e.get("date", "") <= sunday.strftime("%Y-%m-%d"):
                entries.append(e)
        if current.month == 12:
            current = dt(current.year + 1, 1, 1)
        else:
            current = dt(current.year, current.month + 1, 1)

    # Daily totals
    daily_totals = {}
    for e in entries:
        d = e.get("date", "")
        daily_totals[d] = daily_totals.get(d, 0) + e.get("duration_minutes", 0)

    # By type
    by_type = {}
    for e in entries:
        t = e.get("type", "other")
        if t not in by_type:
            by_type[t] = {"count": 0, "minutes": 0}
        by_type[t]["count"] += 1
        by_type[t]["minutes"] += e.get("duration_minutes", 0)

    # By status
    by_status = {}
    for e in entries:
        s = e.get("status", "unknown")
        by_status[s] = by_status.get(s, 0) + 1

    # By priority
    by_priority = {}
    for e in entries:
        p = e.get("priority", "unknown")
        by_priority[p] = by_priority.get(p, 0) + 1

    total_minutes = sum(e.get("duration_minutes", 0) for e in entries)

    # Pending rolling into next week
    index_entries = read_index(db_path)
    pending_rolling = [e for e in index_entries if e.get("date", "") < monday.strftime("%Y-%m-%d")]

    result = {
        "success": True,
        "action": "weekly-review",
        "week_start": monday.strftime("%Y-%m-%d"),
        "week_end": sunday.strftime("%Y-%m-%d"),
        "total_entries": len(entries),
        "total_duration_minutes": total_minutes,
        "total_duration_formatted": format_duration(total_minutes),
        "daily_totals": {d: format_duration(m) for d, m in sorted(daily_totals.items())},
        "by_type": {t: {"count": v["count"], "duration": format_duration(v["minutes"])} for t, v in by_type.items()},
        "by_status": by_status,
        "by_priority": by_priority,
        "pending_rolling": pending_rolling
    }

    format_mode = getattr(args, "format", "json")

    if format_mode == "table":
        print(format_table_weekly_review(result))
        return

    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_summary(args):
    """Generate a time summary for a date range."""
    db_path = get_db_path()

    if not args.from_date or not args.to_date:
        print("Error: Both --from and --to are required for summary", file=sys.stderr)
        sys.exit(1)

    from datetime import datetime as dt

    start = dt.strptime(args.from_date, "%Y-%m-%d")
    end = dt.strptime(args.to_date, "%Y-%m-%d")

    entries = []
    current = start
    while current <= end:
        year_month = current.strftime("%Y-%m")
        month_entries = read_worklog_entries(db_path, year_month)
        for e in month_entries:
            entry_date = e.get("date", "")
            if args.from_date <= entry_date <= args.to_date:
                entries.append(e)
        if current.month == 12:
            current = dt(current.year + 1, 1, 1)
        else:
            current = dt(current.year, current.month + 1, 1)

    # By type
    by_type = {}
    for e in entries:
        t = e.get("type", "other")
        if t not in by_type:
            by_type[t] = {"count": 0, "minutes": 0}
        by_type[t]["count"] += 1
        by_type[t]["minutes"] += e.get("duration_minutes", 0)

    # By status
    by_status = {}
    for e in entries:
        s = e.get("status", "unknown")
        by_status[s] = by_status.get(s, 0) + 1

    # By priority
    by_priority = {}
    for e in entries:
        p = e.get("priority", "unknown")
        by_priority[p] = by_priority.get(p, 0) + 1

    total_minutes = sum(e.get("duration_minutes", 0) for e in entries)

    result = {
        "success": True,
        "from": args.from_date,
        "to": args.to_date,
        "total_entries": len(entries),
        "total_duration_minutes": total_minutes,
        "total_duration_formatted": format_duration(total_minutes),
        "by_type": {t: {"count": v["count"], "duration": format_duration(v["minutes"])} for t, v in by_type.items()},
        "by_status": by_status,
        "by_priority": by_priority
    }

    format_mode = getattr(args, "format", "json")

    if format_mode == "table":
        print(format_table_summary(result))
        return

    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_config_show(args):
    """Show current configuration."""
    db_path = get_db_path()
    config = load_config(db_path)
    print(json.dumps(config, ensure_ascii=False, indent=2))


def cmd_config_add(args):
    """Add a new value to a config field."""
    db_path = get_db_path()
    config = load_config(db_path)

    if args.field not in ["statuses", "types", "priorities"]:
        print(f"Error: Invalid field '{args.field}'. Must be one of: statuses, types, priorities", file=sys.stderr)
        sys.exit(1)

    if args.value in config[args.field]:
        print(f"Value '{args.value}' already exists in '{args.field}'", file=sys.stderr)
        sys.exit(1)

    config[args.field].append(args.value)
    save_config(db_path, config)

    print(json.dumps({
        "success": True,
        "action": "config_updated",
        "field": args.field,
        "added_value": args.value,
        "config": config
    }, ensure_ascii=False, indent=2))


def cmd_install(args):
    """Install worklog to PATH for global access."""
    script_path = Path(__file__).resolve()
    script_name = "worklog"

    if IS_WINDOWS:
        # On Windows, copy to %USERPROFILE%\bin or %APPDATA%\Scripts
        user_bin = Path(os.path.expandvars(r"%USERPROFILE%\bin"))
        if not user_bin.exists():
            user_bin.mkdir(parents=True, exist_ok=True)

        # Copy as .bat wrapper for easy execution
        dest_script = user_bin / "worklog.bat"
        # Create a .bat wrapper that calls python with the script
        bat_content = f'@echo off\npython "{script_path}" %*\n'
        dest_script.write_text(bat_content, encoding="utf-8")
        print(f"Installed: {dest_script}")

        # Also copy .py to same location
        dest_py = user_bin / "worklog.py"
        shutil.copy2(script_path, dest_py)
        print(f"Copied:    {dest_py}")

        # Check if in PATH
        bin_str = str(user_bin)
        path_dirs = os.environ.get("PATH", "").split(os.pathsep)
        if bin_str not in path_dirs:
            print(f"\n  Note: {bin_str} may not be in your PATH.")
            print(f"  Add it with: setx PATH \"{bin_str};%PATH%\"")

        print(f"\n  Usage: worklog <command> [options]")
    else:
        # Unix: try ~/.local/bin first, then /usr/local/bin
        local_bin = Path.home() / ".local" / "bin"
        system_bin = Path("/usr/local/bin")

        # Prefer ~/.local/bin (user-scoped, no sudo)
        if local_bin.exists():
            target_dir = local_bin
        else:
            target_dir = local_bin
            target_dir.mkdir(parents=True, exist_ok=True)
            target_dir = local_bin

        dest = target_dir / "worklog"

        # Use symlink if possible, fallback to copy
        if dest.exists() or dest.is_symlink():
            dest.unlink()

        try:
            os.symlink(script_path, dest)
            print(f"Symlinked: {dest} -> {script_path}")
        except OSError:
            shutil.copy2(script_path, dest)
            # Make executable
            os.chmod(dest, 0o755)
            print(f"Copied:    {dest}")

        print(f"\n  Usage: worklog <command> [options]")

    # Make script executable (Unix only)
    if not IS_WINDOWS:
        try:
            os.chmod(script_path, 0o755)
        except OSError:
            pass


# ============================================================
# Main
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="Work logging assistant - file-based work entry management",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  worklog setup                       Initialize database
  worklog add --content "Meeting" --duration 1h
  worklog today                       List today's entries
  worklog list-pending --format table
  worklog daily-review --format table
  worklog done --match "meeting"
  worklog install                     Install to PATH
        """
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # setup
    setup_parser = subparsers.add_parser("setup", help="Initialize database directory and config")
    setup_parser.add_argument("--path", help="Database path (default: prompt)")

    # add
    add_parser = subparsers.add_parser("add", help="Add a new work entry")
    add_parser.add_argument("--date", help="Work date (YYYY-MM-DD, 'today', 'yesterday', default: today)")
    add_parser.add_argument("--content", help="Work content description (omit for interactive mode)")
    add_parser.add_argument("--type", help="Work type")
    add_parser.add_argument("--duration", help="Duration (e.g., 1.5h, 90m, 2h30m)")
    add_parser.add_argument("--status", help="Status")
    add_parser.add_argument("--priority", help="Priority")
    add_parser.add_argument("--tags", help="Comma-separated tags")
    add_parser.add_argument("--note", help="Additional notes")

    # update
    update_parser = subparsers.add_parser("update", help="Update an existing entry")
    update_parser.add_argument("--id", help="Entry ID")
    update_parser.add_argument("--match", help="Keyword to match in content")
    update_parser.add_argument("--content", help="New content")
    update_parser.add_argument("--type", help="New type")
    update_parser.add_argument("--duration", help="New duration")
    update_parser.add_argument("--status", help="New status")
    update_parser.add_argument("--priority", help="New priority")
    update_parser.add_argument("--tags", help="New tags")
    update_parser.add_argument("--note", help="New note")

    # list-pending
    list_pending_parser = subparsers.add_parser("list-pending", help="List pending entries")
    list_pending_parser.add_argument("--sort-by", choices=["date", "priority"], default="date", help="Sort by")
    list_pending_parser.add_argument("--format", choices=["json", "table"], default="json", help="Output format")

    # list
    list_parser = subparsers.add_parser("list", help="List entries by date")
    list_parser.add_argument("--date", help="Single date (YYYY-MM-DD, 'today', 'yesterday')")
    list_parser.add_argument("--from", dest="from_date", help="Start date (YYYY-MM-DD)")
    list_parser.add_argument("--to", dest="to_date", help="End date (YYYY-MM-DD)")
    list_parser.add_argument("--format", choices=["json", "table"], default="json", help="Output format")

    # done
    done_parser = subparsers.add_parser("done", help="Mark an entry as done")
    done_parser.add_argument("--id", help="Entry ID")
    done_parser.add_argument("--match", help="Keyword to match in content")

    # today
    subparsers.add_parser("today", help="List today's entries (shorthand for list --date today)")

    # daily-review
    daily_parser = subparsers.add_parser("daily-review", help="Generate daily review")
    daily_parser.add_argument("--date", help="Date to review (YYYY-MM-DD, 'today', default: today)")
    daily_parser.add_argument("--format", choices=["json", "table"], default="json", help="Output format")

    # weekly-review
    weekly_parser = subparsers.add_parser("weekly-review", help="Generate weekly review")
    weekly_parser.add_argument("--date", help="Date within the week (YYYY-MM-DD, 'today', default: today)")
    weekly_parser.add_argument("--format", choices=["json", "table"], default="json", help="Output format")

    # summary
    summary_parser = subparsers.add_parser("summary", help="Generate time summary")
    summary_parser.add_argument("--from", dest="from_date", required=True, help="Start date (YYYY-MM-DD)")
    summary_parser.add_argument("--to", dest="to_date", required=True, help="End date (YYYY-MM-DD)")
    summary_parser.add_argument("--format", choices=["json", "table"], default="json", help="Output format")

    # config-show
    subparsers.add_parser("config-show", help="Show current configuration")

    # config-add
    config_add_parser = subparsers.add_parser("config-add", help="Add a value to config")
    config_add_parser.add_argument("--field", required=True, help="Field to update (statuses, types, priorities)")
    config_add_parser.add_argument("--value", required=True, help="Value to add")

    # install
    subparsers.add_parser("install", help="Install to PATH for global access")

    args = parser.parse_args()

    if args.command == "setup":
        cmd_setup(args)
    elif args.command == "add":
        cmd_add(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "list-pending":
        cmd_list_pending(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "done":
        cmd_done(args)
    elif args.command == "today":
        cmd_today(args)
    elif args.command == "daily-review":
        cmd_daily_review(args)
    elif args.command == "weekly-review":
        cmd_weekly_review(args)
    elif args.command == "summary":
        cmd_summary(args)
    elif args.command == "config-show":
        cmd_config_show(args)
    elif args.command == "config-add":
        cmd_config_add(args)
    elif args.command == "install":
        cmd_install(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
