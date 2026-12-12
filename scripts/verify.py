"""Verify the local data in place and compare with a fresh offline reconstruction."""
import argparse
import tempfile
from pathlib import Path

from common import PILOT, checked, pins, verify_model
from prepare import OUTPUTS, as_json, build


def verify():
    expected = pins()
    for name in OUTPUTS:
        checked(PILOT / name, expected[name])
    with tempfile.TemporaryDirectory() as tmp:
        summary = build(Path(tmp))
        for name in OUTPUTS:
            checked(Path(tmp) / name, expected[name])
    print("Verified local files and independent rebuild.", as_json(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="store_true", help="Verify only the base checkpoint")
    parser.add_argument("--size", choices=("1.5b","7b"), default="1.5b")
    args = parser.parse_args()
    try:
        if args.model:
            verify_model(args.size)
        else:
            verify()
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")
