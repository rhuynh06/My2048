import unittest

import numpy as np

from python_version.helpers.evaluate import evaluate_agent
from python_version.game import (
    Action,
    Game2048,
    apply_action,
    encode_board,
    is_game_over,
    valid_actions,
)
from python_version.search import GreedyAgent


class TestGame2048(unittest.TestCase):
    def test_merge_once_per_move_and_score(self):
        board = np.array([[2, 2, 2, 2], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
        moved, changed, score = apply_action(board, "left")

        np.testing.assert_array_equal(
            moved[0], np.array([4, 4, 0, 0])
        )
        self.assertTrue(changed)
        self.assertEqual(score, 8)
        np.testing.assert_array_equal(board[0], np.array([2, 2, 2, 2]))

    def test_moves_in_all_directions(self):
        board = np.array([[0, 2], [0, 2]])
        expected: dict[Action, np.ndarray] = {
            "left": np.array([[2, 0], [2, 0]]),
            "right": np.array([[0, 2], [0, 2]]),
            "up": np.array([[0, 4], [0, 0]]),
            "down": np.array([[0, 0], [0, 4]]),
        }
        for action, expected_board in expected.items():
            with self.subTest(action=action):
                result, changed, score = apply_action(board, action)
                np.testing.assert_array_equal(result, expected_board)
                self.assertEqual(changed, action != "right")
                self.assertEqual(score, 4 if action in ("up", "down") else 0)

    def test_seed_replays_same_game(self):
        first = Game2048(seed=2718)
        second = Game2048(seed=2718)
        self.assertEqual(first.spawn_two_probability, 0.9)
        np.testing.assert_array_equal(first.board, second.board)

        for action in ("left", "up", "right"):
            first_result = first.step(action)
            second_result = second.step(action)
            np.testing.assert_array_equal(first_result[0], second_result[0])
            self.assertEqual(first_result[1:], second_result[1:])

    def test_invalid_moves_do_not_spawn(self):
        env = Game2048(seed=17)
        env.board = np.array(
            [[2, 4, 8, 16], [4, 8, 16, 32], [8, 16, 32, 64], [16, 32, 64, 128]]
        )
        before = env.board.copy()
        _, reward, terminated, info = env.step("left")

        np.testing.assert_array_equal(env.board, before)
        self.assertEqual(reward, -1)
        self.assertFalse(info["moved"])
        self.assertTrue(terminated)

    def test_valid_actions_and_terminal_board(self):
        board = np.array([[2, 4], [8, 16]])
        self.assertEqual(valid_actions(board), ())
        self.assertTrue(is_game_over(board))
        self.assertEqual(valid_actions(np.array([[2, 2], [8, 16]])), ("left", "right"))

    def test_one_hot_state_encoding(self):
        board = np.array([[0, 2], [4, 2048]])
        state = encode_board(board).reshape(2, 2, -1)

        self.assertEqual(state.shape, (2, 2, 17))
        self.assertEqual(int(state[0, 0].sum()), 0)
        self.assertEqual(int(state[0, 1, 1]), 1)
        self.assertEqual(int(state[1, 0, 2]), 1)
        self.assertEqual(int(state[1, 1, 11]), 1)

    def test_large_tiles_use_saturated_state_bucket(self):
        state = encode_board(np.array([[2**20]]))
        self.assertEqual(int(state[-1]), 1)

    def test_seeded_agent_evaluation_is_reproducible(self):
        first = evaluate_agent(
            lambda seed: GreedyAgent(seed=seed), range(3), size=3
        )
        second = evaluate_agent(
            lambda seed: GreedyAgent(seed=seed), range(3), size=3
        )
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
