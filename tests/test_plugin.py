from pathlib import Path

from conftest import load_plugin


def _plugin():
    return load_plugin().Plugin()


def test_open_tasks_skips_frontmatter_fences_and_completed_items():
    content = """---
tasks:
  - [ ] not a vault task
---
# Chapter

- [ ] write the first scene
1. [ ] revise
- [x] finished
```
- [ ] example inside a fence
```
"""

    tasks = _plugin()._open_tasks(content)

    assert [task["line_number"] for task in tasks] == [7, 8]


def test_search_trigger_replaces_results_only_for_task_queries(tmp_path: Path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "chapter.md").write_text("# Chapter\n\n- [ ] write\n", encoding="utf-8")
    plugin = _plugin()
    plugin.notes_dir = notes

    replaced = plugin.on_search("@TASK", ["core result"])

    assert replaced and replaced[0]["path"] == "chapter.md"
    assert plugin.on_search("ordinary query", ["core result"]) is None


def test_scan_vault_ignores_dot_directories_and_non_markdown(tmp_path: Path):
    notes = tmp_path / "notes"
    (notes / ".storyide").mkdir(parents=True)
    (notes / ".storyide" / "state.md").write_text("- [ ] hidden\n", encoding="utf-8")
    (notes / "note.txt").write_text("- [ ] not markdown\n", encoding="utf-8")
    (notes / "chapter.md").write_text("- [ ] visible\n", encoding="utf-8")
    plugin = _plugin()
    plugin.notes_dir = notes

    assert [row["path"] for row in plugin._scan_vault()] == ["chapter.md"]


def test_task_metadata_filters_and_tools(tmp_path: Path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "chapter.md").write_text(
        "# Chapter\n\n"
        "- [ ] 改开头 📅 2026-12-20 ⏫ #主线 @沈砚\n"
        "- [ ] 补渡口 due:2026-12-10 !low #支线\n",
        encoding="utf-8",
    )
    plugin = _plugin()
    plugin.notes_dir = notes

    filtered = plugin.on_search("@task #主线 !high", [])
    assert filtered and filtered[0]["matches"][0]["title"] == "改开头"
    assert filtered[0]["matches"][0]["due"] == "2026-12-20"
    assert filtered[0]["matches"][0]["priority"] == "high"

    listed = plugin.list_tasks({"tags": ["支线"]})
    assert listed["total"] == 1
    assert listed["tasks"][0]["title"] == "补渡口"
    assert listed["tasks"][0]["priority"] == "low"

    summary = plugin.task_summary({})
    assert summary["total"] == 2
    assert summary["priority"]["high"] == 1
