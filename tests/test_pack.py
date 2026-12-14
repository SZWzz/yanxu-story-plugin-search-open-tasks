import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pack_plugin  # noqa: E402


def test_pack_and_verify_round_trip(tmp_path):
    key = tmp_path / "key.json"
    pack_plugin.keygen(key)
    fingerprint = json.loads(key.read_text(encoding="utf-8"))["fingerprint"]

    out = pack_plugin.pack(ROOT, key, tmp_path / "search_open_tasks.yxplugin")
    verified = pack_plugin.verify_package(out.read_bytes())

    assert verified["manifest"]["id"] == "search_open_tasks"
    assert verified["fingerprint"] == fingerprint
    assert "plugin/main.py" in verified["files"]
