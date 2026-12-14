import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_is_headless_and_read_only():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["id"] == "search_open_tasks"
    assert manifest["publisher"] == "Yanxu Story"
    assert manifest["marketplace"]["official"] is True
    assert manifest["permissions"] == ["notes:read", "log"]
    assert "ui:pages" not in manifest["permissions"]
    assert "contributes" not in manifest
