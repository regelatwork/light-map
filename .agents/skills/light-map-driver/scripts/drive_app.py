import argparse
import subprocess
import sys
import time
from urllib.parse import urlparse

import httpx


def main():
    parser = argparse.ArgumentParser(description="Drive the Light Map app via API")
    parser.add_argument("--map", default=None, help="SVG map path (defaults to last used map)")
    parser.add_argument(
        "--tokens", type=int, nargs="+", default=[4, 11, 12], help="Token IDs to test"
    )
    parser.add_argument("--dwell", type=float, default=5.0, help="Dwell time per token")
    parser.add_argument("--stabilize", type=float, default=5.0, help="Menu stabilization time")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Base API URL")
    args = parser.parse_args()

    parsed = urlparse(args.url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8000
    base_url = args.url.rstrip("/")

    # 1. Start App
    cmd = [
        sys.executable,
        "-m",
        "light_map",
        "--debug",
        "--remote-hands",
        "exclusive",
        "--remote-tokens",
        "merge",
        "--remote-host",
        host,
        "--port",
        str(port),
        "--log-level",
        "DEBUG",
    ]
    if args.map:
        cmd.extend(["--map", args.map])

    print(f"Starting app: {' '.join(cmd)}")
    process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

    try:
        # 2. Wait for API
        print("Waiting for API...")
        for _ in range(30):
            try:
                if httpx.get(f"{base_url}/health", timeout=1).status_code == 200:
                    print("API UP.")
                    break
            except Exception:
                time.sleep(1)
        else:
            print("Timed out waiting for API.")
            return

        # 3. Stabilize via Menu (open for dark ArUco contrast, then close via item 0 "< Close")
        print(f"Stabilizing (Menu for {args.stabilize}s)...")
        httpx.post(f"{base_url}/input/action", params={"action": "TRIGGER_MENU"})
        time.sleep(args.stabilize)
        httpx.post(f"{base_url}/menu/interact", params={"index": 0})
        time.sleep(2)

        # 4. Query & Select
        resp = httpx.get(f"{base_url}/state/tokens")
        detected = {t["id"]: (t["world_x"], t["world_y"]) for t in resp.json()}

        for tid in args.tokens:
            if tid in detected:
                wx, wy = detected[tid]
                print(f"Selecting Token {tid} at ({wx:.1f}, {wy:.1f})...")
                for _ in range(max(1, int(args.dwell * 2))):
                    httpx.post(
                        f"{base_url}/input/hands/world",
                        json=[
                            {
                                "world_x": wx,
                                "world_y": wy,
                                "gesture": "Pointing",
                            }
                        ],
                    )
                    time.sleep(0.5)
                cover = httpx.get(f"{base_url}/tactical/cover").json()
                print(f"Tactical cover for Token {tid}: {cover}")
            else:
                print(f"Token {tid} not detected.")

        # 5. Fetch Final Logs
        print("\n--- TACTICAL LOGS ---")
        logs = httpx.get(f"{base_url}/state/logs", params={"lines": 50}).json().get("logs", [])
        for log in logs:
            if "ExclusiveVisionScene" in log or "Tactical" in log:
                print(log)

    finally:
        print("Shutting down...")
        try:
            httpx.post(f"{base_url}/input/action", params={"action": "QUIT"}, timeout=2)
        except Exception:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
