"""Vault-wide open-task search for Yanxu Story.

Typing ``@task`` or ``@tasks`` into the search box replaces the result set with
every note that still has an unchecked checkbox. Optional filters extend the
trigger: ``@task due:overdue``, ``@task #main !high @shenyan``. This plugin is
headless: it has no page and no HTTP route, only the search hook and two
read-only Agent tools.

Task metadata is ordinary Markdown text: ``📅 YYYY-MM-DD`` (or ``due:``),
``⏫/🔼/🔽`` (or ``!high``/``!medium``/``!low``), ``#tag`` and ``@person``.
YAML frontmatter, fenced code blocks and completed checkboxes are skipped.
Every query scans the vault; a large vault pays a cold-scan cost.
"""

from __future__ import annotations

import logging
import os
import re
from datetime import date, timedelta
from html import escape
from pathlib import Path

logger = logging.getLogger("uvicorn.error")

TRIGGERS = {"@task", "@tasks"}
OPEN_TASK_PATTERN = re.compile(
    r'^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+\[ \][ \t]+(\S.*?)[ \t]*$',
    re.MULTILINE,
)
FENCE_OPEN_PATTERN = re.compile(r'^ {0,3}(`{3,}|~{3,})')
DUE_PATTERN = re.compile(r'(?:📅\s*|due:)(\d{4}-\d{2}-\d{2})')
TAG_PATTERN = re.compile(r'(?<!\w)#([\w\u4e00-\u9fff-]+)')
PERSON_PATTERN = re.compile(r'(?<!\w)@([\w\u4e00-\u9fff-]+)')
PRIORITY_TOKENS = {
    '⏫': 'high', '🔼': 'medium', '🔽': 'low',
    '!high': 'high', '!medium': 'medium', '!med': 'medium', '!low': 'low',
}
MAX_TASK_CHARS = 200


def _clean_title(text: str) -> str:
    text = DUE_PATTERN.sub('', text)
    for token in PRIORITY_TOKENS:
        text = text.replace(token, '')
    text = TAG_PATTERN.sub('', text)
    text = PERSON_PATTERN.sub('', text)
    return ' '.join(text.split()).strip()


def _priority(text: str) -> str | None:
    for token, level in PRIORITY_TOKENS.items():
        if token in text:
            return level
    return None


def _due(text: str) -> str | None:
    match = DUE_PATTERN.search(text)
    return match.group(1) if match else None


class Plugin:
    def __init__(self):
        self.name = "Open Task Search"
        self.version = "1.1.0"
        self.enabled = True
        self.notes_dir = Path(".")

    def setup(self, ctx):
        global logger
        logger = ctx.logger
        self.notes_dir = ctx.notes_dir

    def get_tools(self):
        return {"list_tasks": self.list_tasks, "task_summary": self.task_summary}

    def on_search(self, query: str, results: list) -> list | None:
        parsed = self._parse_query(query)
        if parsed is None:
            return None
        notes = []
        for note in self._scan_vault():
            matches = [match for match in note["matches"] if self._matches(match, parsed)]
            if not matches:
                continue
            notes.append({**note, "matches": matches})
        notes.sort(key=self._earliest_due)
        total = sum(len(note['matches']) for note in notes)
        logger.info("search_open_tasks '%s' | %d open tasks in %d notes", query, total, len(notes))
        return notes

    def list_tasks(self, args):
        parsed = self._parse_query("@task")
        parsed.update({key: value for key, value in (args or {}).items() if value})
        limit = min(max(int(parsed.pop("limit", 50) or 50), 1), 100)
        tasks = self._flat_tasks(parsed)
        return {"tasks": tasks[:limit], "total": len(tasks)}

    def task_summary(self, args):
        tasks = self._flat_tasks(self._parse_query("@task"))
        today = date.today()
        buckets = {"overdue": 0, "today": 0, "week": 0, "later": 0, "none": 0}
        priorities = {"high": 0, "medium": 0, "low": 0, "none": 0}
        for task in tasks:
            due = task.get("due")
            if not due:
                buckets["none"] += 1
            else:
                value = date.fromisoformat(due)
                if value < today:
                    buckets["overdue"] += 1
                elif value == today:
                    buckets["today"] += 1
                elif value <= today + timedelta(days=7):
                    buckets["week"] += 1
                else:
                    buckets["later"] += 1
            priorities[task.get("priority") or "none"] += 1
        return {"total": len(tasks), "due": buckets, "priority": priorities}

    def _flat_tasks(self, filters: dict) -> list:
        tasks = []
        for note in self._scan_vault():
            for match in note["matches"]:
                if not self._matches(match, filters):
                    continue
                tasks.append({
                    "title": match["title"],
                    "note": note["name"],
                    "path": note["path"],
                    "line": match["line_number"],
                    "due": match.get("due"),
                    "priority": match.get("priority"),
                    "tags": match.get("tags", []),
                    "people": match.get("people", []),
                })
        tasks.sort(key=lambda task: (task["due"] or "9999-12-31", task["path"], task["line"]))
        return tasks

    def _parse_query(self, query: str) -> dict | None:
        tokens = query.strip().split()
        if not tokens or tokens[0].lower() not in TRIGGERS:
            return None
        filters = {}
        for token in tokens[1:]:
            if token.startswith("due:"):
                filters["due"] = token[4:]
            elif token.startswith("#"):
                filters.setdefault("tags", []).append(token[1:])
            elif token.startswith("!"):
                filters["priority"] = token[1:]
            elif token.startswith("@"):
                filters.setdefault("people", []).append(token[1:])
        return filters

    def _matches(self, match: dict, filters: dict) -> bool:
        due_filter = filters.get("due")
        if due_filter:
            due = match.get("due")
            today = date.today()
            if due_filter == "overdue":
                if not due or date.fromisoformat(due) >= today:
                    return False
            elif due_filter == "today":
                if due != today.isoformat():
                    return False
            elif due_filter == "week":
                if not due or not (today <= date.fromisoformat(due) <= today + timedelta(days=7)):
                    return False
            elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_filter):
                if due != due_filter:
                    return False
        if filters.get("priority") and match.get("priority") != filters["priority"]:
            return False
        for tag in filters.get("tags", []):
            if tag not in match.get("tags", []):
                return False
        for person in filters.get("people", []):
            if person not in match.get("people", []):
                return False
        return True

    def _earliest_due(self, note: dict) -> tuple:
        values = [match.get("due") or "9999-12-31" for match in note["matches"]]
        return (min(values), note["path"].lower())

    def _scan_vault(self) -> list:
        notes = []
        for root, dirnames, filenames in os.walk(self.notes_dir):
            dirnames[:] = [d for d in dirnames if not d.startswith('.')]
            root_path = Path(root)
            for filename in filenames:
                if filename.startswith('.') or not filename.endswith('.md'):
                    continue
                full_path = root_path / filename
                try:
                    content = full_path.read_text(encoding='utf-8')
                except Exception:
                    continue
                matches = self._open_tasks(content)
                if not matches:
                    continue
                relative_path = full_path.relative_to(self.notes_dir)
                notes.append({
                    "name": full_path.stem,
                    "path": relative_path.as_posix(),
                    "folder": relative_path.parent.as_posix() if str(relative_path.parent) != "." else "",
                    "matches": matches,
                })
        return notes

    def _open_tasks(self, content: str) -> list:
        matches = []
        content = self._blank_non_task_regions(content)
        for match in OPEN_TASK_PATTERN.finditer(content):
            text = match.group(1)
            due = _due(text)
            priority = _priority(text)
            tags = TAG_PATTERN.findall(text)
            people = PERSON_PATTERN.findall(text)
            title = _clean_title(text) or text
            if len(title) > MAX_TASK_CHARS:
                title = title[:MAX_TASK_CHARS].rstrip() + '…'
            matches.append({
                "line_number": content.count('\n', 0, match.start()) + 1,
                "context": f'☐ <mark class="search-highlight">{escape(title)}</mark>',
                "title": title,
                "due": due,
                "priority": priority,
                "tags": tags,
                "people": people,
            })
        return matches

    def _blank_non_task_regions(self, content: str) -> str:
        lines = content.split('\n')
        first_body_line = 0
        if lines and lines[0].strip() == '---':
            for i in range(1, len(lines)):
                if lines[i].strip() == '---':
                    lines[:i + 1] = [''] * (i + 1)
                    first_body_line = i + 1
                    break
        fence_char = None
        fence_len = 0
        for i in range(first_body_line, len(lines)):
            line = lines[i]
            if fence_char is None:
                opener = FENCE_OPEN_PATTERN.match(line)
                if opener:
                    fence_char = opener.group(1)[0]
                    fence_len = len(opener.group(1))
                    lines[i] = ''
                continue
            closer = FENCE_OPEN_PATTERN.match(line)
            lines[i] = ''
            if (closer and closer.group(1)[0] == fence_char
                    and len(closer.group(1)) >= fence_len
                    and not line[closer.end():].strip()):
                fence_char = None
                fence_len = 0
        return '\n'.join(lines)
