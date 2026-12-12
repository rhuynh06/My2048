import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch

from python_version.game import ACTIONS, apply_action
from python_version.helpers.animation import motion, tiles
from python_version.rl.train import train_agent


class TestProgress(unittest.TestCase):
    def test_resume_preserves_replay_and_policy_updates(self):
        with TemporaryDirectory() as directory:
            for name in ("per-double-dqn", "ppo"):
                path = Path(directory) / name
                expected, history = train_agent(name, episodes=2)
                train_agent(name, episodes=1, checkpoint=path)
                actual, resumed = train_agent(name, episodes=2, checkpoint=path)
                self.assertEqual(history, resumed)
                network = "online" if hasattr(actual, "online") else "network"
                torch.testing.assert_close(getattr(expected, network).state_dict(),
                                           getattr(actual, network).state_dict(), rtol=0, atol=0)

    def test_slide_destinations_and_spawn(self):
        board = np.array([[2, 2, 4, 4], [2, 0, 4, 4], [2, 2, 0, 0], [2, 2, 0, 0]])
        for action in ACTIONS:
            paths = motion(board, action)
            moved = np.zeros_like(board)
            for _, target, value in paths:
                moved[target] += value
            np.testing.assert_array_equal(moved, apply_action(board, action)[0])
            spawn = tuple(np.argwhere(moved == 0)[0])
            moved[spawn] = 2
            scales = {(r, c): scale for r, c, _, scale in tiles(moved, paths, .8)}
            self.assertTrue(0 < scales[spawn] < 1)
            self.assertGreater(max(scales.values()), 1)
