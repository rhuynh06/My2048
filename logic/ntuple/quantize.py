"""Export the trained 4×4 lookup tables for the static worker."""
from pathlib import Path
import sys

import numpy as np


def export(source: Path, destination: Path):
    with source.open("rb") as stream:
        header = stream.read(168)
        if header[:8] != b"NT4x5v1\0" or len(header) != 168 or max(header[8:]) >= 16:
            raise ValueError("Invalid n-tuple header")
        weights = np.fromfile(stream, dtype="<f4", count=4 * 16**5)
        if weights.size != 4 * 16**5 or stream.read(1):
            raise ValueError("Invalid table length")
    with np.errstate(over="raise"):
        half = weights.astype("<f2")
    if not np.isfinite(half).all():
        raise ValueError("Non-finite weight")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(b"NT4x5h1\0" + header[8:] + half.tobytes())


if __name__ == "__main__":
    export(Path(sys.argv[1]), Path(__file__).resolve().parents[2] / "frontend/public/models/ntuple-f16-v1.bin")
