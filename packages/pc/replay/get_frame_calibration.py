"""Retrieve Steam Frame calibration over SSH for qlhs_replay."""

import argparse
import json
from pathlib import Path
import subprocess


DEFAULT_OUTPUT = Path(__file__).resolve().parents[3] / "out" / "frame-calibration.json"
REMOTE_COMMAND = (
    "cat /persist/xrservice.json && printf '\\n' && "
    "cat /persist/device_config.json"
)


def retrieve_calibration(host, output):
    result = subprocess.run(
        ["ssh", "-T", "--", host, REMOTE_COMMAND],
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=True,
    )
    decoder = json.JSONDecoder()
    text = result.stdout.lstrip()
    xrservice, end = decoder.raw_decode(text)
    text = text[end:].lstrip()
    device_config, end = decoder.raw_decode(text)
    if text[end:].strip() or not isinstance(xrservice, dict) or not isinstance(device_config, dict):
        raise ValueError("SSH output must contain exactly two calibration JSON objects")

    calibration = {
        "kind": "steam_frame",
        "xrservice": xrservice,
        "device_config": device_config,
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as file:
        json.dump(calibration, file, indent=2)
        file.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="SSH destination, e.g. user@frame-address")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help=f"output JSON file (default: {DEFAULT_OUTPUT})")
    args = parser.parse_args()
    try:
        retrieve_calibration(args.host, args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"error: {error}\n")
    print(f"Calibration saved to {args.output}")


if __name__ == "__main__":
    main()
