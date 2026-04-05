#!/usr/bin/env python3
"""
Work logging assistant - file-based work entry management.

All data is stored under ASSISTANT_DB_PATH as JSONL files.
"""

import argparse
import json
import os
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


def get_db_path() -> Path:
    """Get the database path from environment variable."""
    db_path = os.environ.get("ASSISTANT_DB_PATH")
    if not db_path:
        print("Error: ASSISTANT_DB_PATH environment variable is not set.", file=sys.stderr)
        sys.exit(1)
    # Expand ~ and shell variables like $HOME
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
    # Simple approach: just append the timezone offset
    # For Asia/Hong_Kong, this is +08:00
    now = datetime.now()
    # Get UTC offset for the timezone
    import zoneinfo
    try:
        tzinfo = zoneinfo.ZoneInfo(tz)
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
    import re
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


# === Commands ===

def cmd_add(args):
    """Add a new work entry."""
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
    
    # Write back to worklog
    year_month = "-".join(entry["date"].split("-")[:2])
    entries = read_worklog_entries(db_path, year_month)
    for i, e in enumerate(entries):
        if e["id"] == entry["id"]:
            entries[i] = entry
            break
    write_worklog_entries(db_path, year_month, entries)
    
    # Update index
    if old_status == "done" and entry["status"] != "done":
        # Was done, now not done - add to index
        add_to_index(db_path, entry)
    elif old_status != "done" and entry["status"] == "done":
        # Was not done, now done - remove from index
        remove_from_index(db_path, entry["id"])
    elif entry["status"] != "done":
        # Still not done, update in index
        update_in_index(db_path, entry)
    
    print(json.dumps({
        "success": True,
        "action": "updated",
        "entry": entry
    }, ensure_ascii=False, indent=2))


def cmd_list_pending(args):
    """List all pending (non-done) entries."""
    db_path = get_db_path()
    entries = read_index(db_path)
    
    if not entries:
        print(json.dumps({"success": True, "entries": [], "message": "No pending entries"}, ensure_ascii=False))
        return
    
    # Sort
    if args.sort_by == "priority":
        priority_order = {"high": 0, "medium": 1, "low": 2, "unknown": 3}
        entries.sort(key=lambda e: priority_order.get(e.get("priority", "medium"), 1))
    else:  # date
        entries.sort(key=lambda e: e.get("date", ""))
    
    print(json.dumps({
        "success": True,
        "count": len(entries),
        "sort_by": args.sort_by,
        "entries": entries
    }, ensure_ascii=False, indent=2))


def cmd_list(args):
    """List entries by date or date range."""
    db_path = get_db_path()
    
    entries = []
    
    if args.date:
        year_month = "-".join(args.date.split("-")[:2])
        month_entries = read_worklog_entries(db_path, year_month)
        entries = [e for e in month_entries if e.get("date") == args.date]
    elif args.from_date and args.to_date:
        # Scan all months in range
        from datetime import datetime as dt
        start = dt.strptime(args.from_date, "%Y-%m-%d")
        end = dt.strptime(args.to_date, "%Y-%m-%d")
        
        current = start
        while current <= end:
            year_month = current.strftime("%Y-%m")
            month_entries = read_worklog_entries(db_path, year_month)
            for e in month_entries:
                entry_date = e.get("date", "")
                if args.from_date <= entry_date <= args.to_date:
                    entries.append(e)
            # Move to next month
            if current.month == 12:
                current = dt(current.year + 1, 1, 1)
            else:
                current = dt(current.year, current.month + 1, 1)
    else:
        # Default to today
        today = datetime.now().strftime("%Y-%m-%d")
        year_month = "-".join(today.split("-")[:2])
        month_entries = read_worklog_entries(db_path, year_month)
        entries = [e for e in month_entries if e.get("date") == today]
    
    # Sort by date then by created_at
    entries.sort(key=lambda e: (e.get("date", ""), e.get("created_at", "")))
    
    print(json.dumps({
        "success": True,
        "count": len(entries),
        "entries": entries
    }, ensure_ascii=False, indent=2))


def cmd_done(args):
    """Mark an entry as done."""
    db_path = get_db_path()
    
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
            print("Please specify --id to mark a specific entry as done.", file=sys.stderr)
            sys.exit(1)
        else:
            entry = matches[0]
    else:
        print("Error: Either --id or --match is required", file=sys.stderr)
        sys.exit(1)
    
    # Update status
    entry["status"] = "done"
    entry["updated_at"] = get_current_timestamp()
    
    # Write back
    year_month = "-".join(entry["date"].split("-")[:2])
    entries = read_worklog_entries(db_path, year_month)
    for i, e in enumerate(entries):
        if e["id"] == entry["id"]:
            entries[i] = entry
            break
    write_worklog_entries(db_path, year_month, entries)
    
    # Remove from index
    remove_from_index(db_path, entry["id"])
    
    print(json.dumps({
        "success": True,
        "action": "marked_done",
        "entry": entry
    }, ensure_ascii=False, indent=2))


def cmd_daily_review(args):
    """Generate a daily review."""
    db_path = get_db_path()
    
    date = args.date or datetime.now().strftime("%Y-%m-%d")
    year_month = "-".join(date.split("-")[:2])
    
    entries = read_worklog_entries(db_path, year_month)
    day_entries = [e for e in entries if e.get("date") == date]
    
    # Get pending items from index (carried over)
    pending = read_index(db_path)
    pending_before = [e for e in pending if e.get("date", "") < date]
    
    # Calculate totals
    total_minutes = sum(e.get("duration_minutes", 0) for e in day_entries)
    
    # Group by type
    by_type = {}
    for e in day_entries:
        t = e.get("type", "other")
        if t not in by_type:
            by_type[t] = {"count": 0, "minutes": 0}
        by_type[t]["count"] += 1
        by_type[t]["minutes"] += e.get("duration_minutes", 0)
    
    print(json.dumps({
        "success": True,
        "date": date,
        "entries": day_entries,
        "total_duration_minutes": total_minutes,
        "total_duration_formatted": format_duration(total_minutes),
        "by_type": by_type,
        "pending_from_before": pending_before
    }, ensure_ascii=False, indent=2))


def cmd_weekly_review(args):
    """Generate a weekly review."""
    db_path = get_db_path()
    
    from datetime import datetime as dt, timedelta
    
    # Get the date and calculate week (Monday-Sunday)
    date_str = args.date or datetime.now().strftime("%Y-%m-%d")
    date = dt.strptime(date_str, "%Y-%m-%d")
    
    # Find Monday of the week
    days_since_monday = date.weekday()
    monday = date - timedelta(days=days_since_monday)
    sunday = monday + timedelta(days=6)
    
    # Collect all entries in the week
    entries = []
    current = monday
    while current <= sunday:
        year_month = current.strftime("%Y-%m")
        month_entries = read_worklog_entries(db_path, year_month)
        for e in month_entries:
            if e.get("date") == current.strftime("%Y-%m-%d"):
                entries.append(e)
        current += timedelta(days=1)
    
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
    
    # Status distribution
    by_status = {}
    for e in entries:
        s = e.get("status", "unknown")
        by_status[s] = by_status.get(s, 0) + 1
    
    # Priority distribution
    by_priority = {}
    for e in entries:
        p = e.get("priority", "unknown")
        by_priority[p] = by_priority.get(p, 0) + 1
    
    # Pending rolling into next week
    pending = read_index(db_path)
    pending_rolling = [e for e in pending if e.get("date", "") <= sunday.strftime("%Y-%m-%d") and e.get("status") != "done"]
    
    total_minutes = sum(e.get("duration_minutes", 0) for e in entries)
    
    print(json.dumps({
        "success": True,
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
    }, ensure_ascii=False, indent=2))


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
    
    print(json.dumps({
        "success": True,
        "from": args.from_date,
        "to": args.to_date,
        "total_entries": len(entries),
        "total_duration_minutes": total_minutes,
        "total_duration_formatted": format_duration(total_minutes),
        "by_type": {t: {"count": v["count"], "duration": format_duration(v["minutes"])} for t, v in by_type.items()},
        "by_status": by_status,
        "by_priority": by_priority
    }, ensure_ascii=False, indent=2))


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


def main():
    parser = argparse.ArgumentParser(description="Work logging assistant")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # add
    add_parser = subparsers.add_parser("add", help="Add a new work entry")
    add_parser.add_argument("--date", help="Work date (YYYY-MM-DD, default: today)")
    add_parser.add_argument("--content", required=True, help="Work content description")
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
    
    # list
    list_parser = subparsers.add_parser("list", help="List entries by date")
    list_parser.add_argument("--date", help="Single date (YYYY-MM-DD)")
    list_parser.add_argument("--from", dest="from_date", help="Start date (YYYY-MM-DD)")
    list_parser.add_argument("--to", dest="to_date", help="End date (YYYY-MM-DD)")
    
    # done
    done_parser = subparsers.add_parser("done", help="Mark an entry as done")
    done_parser.add_argument("--id", help="Entry ID")
    done_parser.add_argument("--match", help="Keyword to match in content")
    
    # daily-review
    daily_parser = subparsers.add_parser("daily-review", help="Generate daily review")
    daily_parser.add_argument("--date", help="Date to review (YYYY-MM-DD, default: today)")
    
    # weekly-review
    weekly_parser = subparsers.add_parser("weekly-review", help="Generate weekly review")
    weekly_parser.add_argument("--date", help="Date within the week (YYYY-MM-DD, default: today)")
    
    # summary
    summary_parser = subparsers.add_parser("summary", help="Generate time summary")
    summary_parser.add_argument("--from", dest="from_date", required=True, help="Start date (YYYY-MM-DD)")
    summary_parser.add_argument("--to", dest="to_date", required=True, help="End date (YYYY-MM-DD)")
    
    # config-show
    subparsers.add_parser("config-show", help="Show current configuration")
    
    # config-add
    config_add_parser = subparsers.add_parser("config-add", help="Add a value to config")
    config_add_parser.add_argument("--field", required=True, help="Field to update (statuses, types, priorities)")
    config_add_parser.add_argument("--value", required=True, help="Value to add")
    
    args = parser.parse_args()
    
    if args.command == "add":
        cmd_add(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "list-pending":
        cmd_list_pending(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "done":
        cmd_done(args)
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
    else:
        parser.print_help()


if __name__ == "__main__":
    main()