# Changelog

## 1.1.0 — 2026-12-14

- `@task` filters: `due:overdue|today|week|YYYY-MM-DD`, `#tag`, `!high|!medium|!low`, `@person`.
- Task metadata parsing: due, priority, tags, people; result titles strip metadata.
- Agent tools: `list_tasks` and `task_summary` (read-only).
- Results sort by earliest due date, then path.
- Manifest schema 2 + `agent:tools`; still no page/route.

## 1.0.0 — 2026-12-14

- Initial standalone release.
