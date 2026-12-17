import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from logic.game import valid_actions
from logic.ntuple.agent import NTupleAgent
from logic.ntuple.quantize import export


class TestNTuple(unittest.TestCase):
    def test_reject_invalid_model(self):
        with tempfile.NamedTemporaryFile() as file:
            with self.assertRaises(ValueError):
                NTupleAgent(file.name)

    def test_half_weights_accumulate_in_float32(self):
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "original.bin"
            half = Path(directory) / "half.bin"
            with original.open("wb") as stream:
                stream.write(b"NT4x5v1\0" + bytes(160))
                weights = np.zeros((4, 16**5), dtype="<f4")
                weights[:, 0] = [1024, 0.25, -1024, 0.125]
                weights.tofile(stream)
            export(original, half)
            model = NTupleAgent(half)
            self.assertEqual(model.values(np.zeros((1, 4, 4)))[0], 3.0)
            half.write_bytes(half.read_bytes()[:-2])
            with self.assertRaises(ValueError):
                NTupleAgent(half)

    @unittest.skipUnless(shutil.which("c++"), "C++17 compiler required")
    def test_train_and_load(self):
        source = Path(__file__).resolve().parents[1] / "ntuple" / "trainer.cpp"
        with tempfile.TemporaryDirectory() as directory:
            trainer = Path(directory) / "trainer"
            weights = Path(directory) / "model.bin"
            subprocess.run(["c++", "-O2", "-std=c++17", source, "-o", trainer], check=True)
            subprocess.run([trainer, "50", "1", weights], check=True, capture_output=True)
            model = NTupleAgent(weights)
            for size in (3, 5):
                with self.subTest(size=size):
                    subprocess.run([trainer, "50", "1", weights, str(size)], check=True, capture_output=True)
                    reference = NTupleAgent(weights)
                    half = weights.with_suffix(".half")
                    export(weights, half)
                    shipped = NTupleAgent(half)
                    self.assertEqual(shipped.size, size)
                    np.testing.assert_array_equal(reference.patterns, shipped.patterns)
                    np.testing.assert_array_equal(reference.weights.astype(np.float16), shipped.weights)
                    grid = np.zeros((size, size), dtype=int)
                    grid[0, :2] = 2
                    scores = shipped.values(np.stack([grid, np.rot90(grid), grid.T]))
                    np.testing.assert_allclose(scores, scores[0], rtol=1e-5)
                    with self.assertRaises(ValueError):
                        shipped.values(np.zeros((1, 4, 4)))
        board = np.array([[2,2,4,8], [4,2,0,0], [0,0,0,0], [2,0,0,0]])
        scores = model.values(np.stack([board, np.rot90(board), board.T]))
        self.assertGreater(scores[0], 0)
        np.testing.assert_allclose(scores, scores[0], rtol=1e-5)
        legal = valid_actions(board)
        self.assertIn(model.choose_action(board, legal), legal)
        with self.assertRaises(ValueError):
            model.choose_action(board[:3, :3], ("left",))
        with self.assertRaises(ValueError):
            model.choose_action(board, ())
