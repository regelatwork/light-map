---
name: light-map-driver
description: >-
  Automate and drive the Light Map application via its Remote Driver API. Use
  when debugging tactical logic, verifying token detection, or performing
  end-to-end integration tests that require starting the app, stabilizing ArUco
  detection, and simulating hand/token inputs.
---

# Light Map Driver

This skill standardizes the "Lifecycle Loop" for driving the Light Map application through its Remote Driver HTTP API.

## Core Workflow

1. **Start & Stabilize:** Launch the app with `--remote-hands exclusive --remote-tokens merge`, wait for `GET /health`, open the menu via `POST /input/action?action=TRIGGER_MENU` for 5–10s to improve ArUco contrast for physical tokens, then close it via `POST /menu/interact?index=0`.
2. **Interact:** Inject mock tokens (`POST /input/tokens`) or query detected physical tokens (`GET /state/tokens`), then simulate a dwell by pointing at target coordinates (`POST /input/hands/world`) for 2+ seconds (or toggle exclusive vision directly via `POST /actions/exclusive-vision`).
3. **Verify:** Check `GET /tactical/cover` and `GET /state/logs` for tactical results.
4. **Shutdown:** Gracefully close the app via `POST /input/action?action=QUIT`.

## Bundled Resources

- **[`scripts/drive_app.py`](scripts/drive_app.py)**: Lifecycle automation script. Run with `.venv/bin/python .agents/skills/light-map-driver/scripts/drive_app.py`.
- **[`references/physical-setup.md`](references/physical-setup.md)**: Guidelines for working with a physical table and miniatures.
- **[`references/simulated-testing.md`](references/simulated-testing.md)**: Patterns for mock token injection and headless logic verification.

## Example Triggers

- "Drive the app to verify the wall at X=150."
- "Start the map bd514.svg and check cover for Wendy."
- "Perform a 10-second stabilization run for the physical tokens."
