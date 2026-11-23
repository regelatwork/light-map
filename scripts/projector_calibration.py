import argparse
import os
import sys


# Ensure we can import the local package when invoked directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from light_map.calibration.cli import run_projector_calibrate


def main():
    parser = argparse.ArgumentParser(description="Projector and Camera Calibration")
    parser.add_argument(
        "--base-dir",
        type=str,
        help="Override base directory for config and data",
        default=None,
    )
    parser.add_argument(
        "--steps",
        nargs="+",
        choices=["projector", "ppi", "extrinsics"],
        default=["projector", "ppi", "extrinsics"],
        help="Calibration steps to run (default: all)",
    )
    args = parser.parse_args()
    run_projector_calibrate(args)


if __name__ == "__main__":
    main()
