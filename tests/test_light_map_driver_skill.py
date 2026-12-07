import importlib.util
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock


SKILL_DIR = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "light-map-driver"
SKILL_MD = SKILL_DIR / "SKILL.md"
DRIVE_APP_PY = SKILL_DIR / "scripts" / "drive_app.py"


def _load_drive_app_module():
    spec = importlib.util.spec_from_file_location("drive_app", DRIVE_APP_PY)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_skill_frontmatter_is_valid():
    content = SKILL_MD.read_text(encoding="utf-8")
    lines = content.splitlines()
    assert lines[0].strip() == "---", "SKILL.md must start with YAML frontmatter '---'"
    closing_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    assert closing_idx is not None, "SKILL.md must have a closing '---' for YAML frontmatter"

    frontmatter = "\n".join(lines[1:closing_idx])
    assert "name: light-map-driver" in frontmatter
    assert "description:" in frontmatter


def test_skill_bundled_resources_exist():
    assert DRIVE_APP_PY.is_file()
    assert (SKILL_DIR / "references" / "physical-setup.md").is_file()
    assert (SKILL_DIR / "references" / "simulated-testing.md").is_file()


def test_drive_app_lifecycle_uses_valid_remote_driver_endpoints(monkeypatch):
    drive_app = _load_drive_app_module()

    mock_proc = MagicMock()
    popen_calls = []

    def fake_popen(cmd, **kwargs):
        popen_calls.append((cmd, kwargs))
        return mock_proc

    get_calls = []
    post_calls = []

    def fake_get(url, **kwargs):
        get_calls.append((url, kwargs))
        resp = MagicMock()
        resp.status_code = 200
        if url.endswith("/health"):
            resp.json.return_value = {"status": "ok"}
        elif url.endswith("/state/tokens"):
            resp.json.return_value = [{"id": 4, "world_x": 100.0, "world_y": 200.0}]
        elif url.endswith("/tactical/cover"):
            resp.json.return_value = {"11": {"ac_bonus": 2, "reflex_bonus": 2}}
        elif url.endswith("/state/logs"):
            resp.json.return_value = {"logs": ["INFO - Entered ExclusiveVisionScene for token 4"]}
        else:
            resp.json.return_value = {}
        return resp

    def fake_post(url, **kwargs):
        post_calls.append((url, kwargs))
        resp = MagicMock()
        resp.status_code = 200
        return resp

    monkeypatch.setattr(drive_app.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(drive_app.time, "sleep", lambda _s: None)
    monkeypatch.setattr(drive_app.httpx, "get", fake_get)
    monkeypatch.setattr(drive_app.httpx, "post", fake_post)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "drive_app.py",
            "--tokens",
            "4",
            "--dwell",
            "1.0",
            "--stabilize",
            "1.0",
            "--url",
            "http://127.0.0.1:8123",
        ],
    )

    drive_app.main()

    assert len(popen_calls) == 1
    cmd = popen_calls[0][0]
    assert cmd[0] == sys.executable
    assert cmd[1:3] == ["-m", "light_map"]
    assert "--map" not in cmd
    assert "--remote-host" in cmd and "127.0.0.1" in cmd
    assert "--port" in cmd and "8123" in cmd

    post_urls = [url for url, _ in post_calls]
    assert not any(url.endswith("/input/actions") for url in post_urls), (
        "Must use /input/action (singular), not /input/actions"
    )

    # Open menu via POST /input/action?action=TRIGGER_MENU
    assert any(
        url == "http://127.0.0.1:8123/input/action"
        and kwargs.get("params") == {"action": "TRIGGER_MENU"}
        for url, kwargs in post_calls
    )
    # Close menu via POST /menu/interact?index=0
    assert any(
        url == "http://127.0.0.1:8123/menu/interact" and kwargs.get("params") == {"index": 0}
        for url, kwargs in post_calls
    )
    # Dwell via POST /input/hands/world without stale unit_direction field
    hand_posts = [
        kwargs["json"]
        for url, kwargs in post_calls
        if url == "http://127.0.0.1:8123/input/hands/world"
    ]
    assert len(hand_posts) >= 2
    assert hand_posts[0] == [{"world_x": 100.0, "world_y": 200.0, "gesture": "Pointing"}]

    # Fetch cover via GET /tactical/cover
    assert any(url == "http://127.0.0.1:8123/tactical/cover" for url, _ in get_calls)

    # Graceful shutdown via POST /input/action?action=QUIT
    assert any(
        url == "http://127.0.0.1:8123/input/action" and kwargs.get("params") == {"action": "QUIT"}
        for url, kwargs in post_calls
    )
    mock_proc.wait.assert_called()


def test_drive_app_terminates_process_on_wait_timeout(monkeypatch):
    drive_app = _load_drive_app_module()

    mock_proc = MagicMock()
    mock_proc.wait.side_effect = [subprocess.TimeoutExpired(cmd="light_map", timeout=5), 0]

    monkeypatch.setattr(drive_app.subprocess, "Popen", lambda *a, **kw: mock_proc)
    monkeypatch.setattr(drive_app.time, "sleep", lambda _s: None)
    monkeypatch.setattr(
        drive_app.httpx,
        "get",
        MagicMock(side_effect=RuntimeError("API unreachable")),
    )
    monkeypatch.setattr(drive_app.httpx, "post", MagicMock())
    monkeypatch.setattr(sys, "argv", ["drive_app.py"])

    drive_app.main()

    mock_proc.terminate.assert_called_once()
