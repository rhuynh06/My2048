"""Export the trained lookup tables for the static worker."""
from pathlib import Path
import sys

import numpy as np

from logic.ntuple.agent import NTupleAgent


def export(source: Path, destination: Path | None = None):
    model = NTupleAgent(source)
    if model.weights.dtype != "<f4":
        raise ValueError("Expected Float32 weights")
    if destination is None:
        suffix = "" if model.size == 4 else f"-{model.size}"
        destination = Path(__file__).resolve().parents[2] / f"frontend/public/models/ntuple{suffix}-f16-v1.bin"
    with np.errstate(over="raise"):
        half = model.weights.astype("<f2")
    destination.parent.mkdir(parents=True, exist_ok=True)
    header = f"NT{model.size}x5h1\0".encode("ascii")
    destination.write_bytes(header + model.patterns.tobytes() + half.tobytes())


if __name__ == "__main__":
    export(Path(sys.argv[1]))
