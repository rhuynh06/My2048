import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from logic.game import valid_actions
from logic.ntuple.agent import NTupleAgent


class TestNTuple(unittest.TestCase):
    def test_reject_invalid_model(self):
        with tempfile.NamedTemporaryFile() as file:
            with self.assertRaises(ValueError):
                NTupleAgent(file.name)

    @unittest.skipUnless(shutil.which("c++"), "C++17 compiler required")
    def test_train_and_load(self):
        source = Path(__file__).resolve().parents[1] / "ntuple" / "trainer.cpp"
        with tempfile.TemporaryDirectory() as directory:
            trainer = Path(directory) / "trainer"
            weights = Path(directory) / "model.bin"
            subprocess.run(["c++", "-O2", "-std=c++17", source, "-o", trainer], check=True)
            subprocess.run([trainer, "50", "1", weights], check=True, capture_output=True)
            model = NTupleAgent(weights)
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
