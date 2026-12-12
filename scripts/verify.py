"""Verify the local data in place and compare with a fresh offline reconstruction."""
import tempfile
from pathlib import Path

from common import PILOT, checked, pins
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
    verify()
