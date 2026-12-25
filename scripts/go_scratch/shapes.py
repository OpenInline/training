"""Decoder dimensions and tied parameter counts for the Go experiments."""
from .model import SHAPES, Shape

CONFIGS = {
    "Go50-P0-A": SHAPES["A"],
    "Go50": SHAPES["B"],
    "Go100": Shape(layers=16, width=640, heads=10, ff=2048),
    "Go250": Shape(layers=16, width=1024, heads=16, ff=3328),
}

if __name__ == "__main__":
    for label, shape in CONFIGS.items():
        print(f"{label:10} {shape.parameters:>11,} parameters")
