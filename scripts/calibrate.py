import argparse
import os
import sys


# Ensure we can import the local package when invoked directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from light_map.calibration.cli import run_calibrate


def main():
    parser = argparse.ArgumentParser(description="Camera Intrinsics Calibration")
    parser.add_argument(
        "--base-dir",
        type=str,
        help="Override base directory for config and data",
        default=None,
    )
    parser.add_argument(
        "--image-dir",
        type=str,
        help="Directory containing calibration images",
        default="./images",
    )
    args = parser.parse_args()
    run_calibrate(args)


if __name__ == "__main__":
    main()
