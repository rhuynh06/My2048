import unittest
from unittest.mock import patch

import numpy as np

from logic.game import valid_actions
from logic.search import ExpectimaxAgent, GreedyAgent, MCTSAgent


class TestSearchAgents(unittest.TestCase):
    def setUp(self):
        self.board = np.array(
            [[2, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 2]]
        )

    def test_agents_choose_only_legal_actions(self):
        legal = valid_actions(self.board)
        agents = (
            GreedyAgent(),
            ExpectimaxAgent(depth=1),
            MCTSAgent(iterations=8, rollout_depth=4, seed=7),
        )
        for agent in agents:
            with self.subTest(agent=type(agent).__name__):
                self.assertIn(agent.choose_action(self.board, legal), legal)

    def test_expectimax_evaluates_all_empty_cells(self):
        agent = ExpectimaxAgent(depth=1)
        board = np.array([[2, 0, 0], [0, 0, 0], [0, 0, 0]])
        expected = 0.0
        empties = np.argwhere(board == 0)
        for row, column in empties:
            spawned_two = board.copy()
            spawned_two[row, column] = 2
            spawned_four = board.copy()
            spawned_four[row, column] = 4
            expected += (
                0.9 * agent._player_value(spawned_two, 0)
                + 0.1 * agent._player_value(spawned_four, 0)
            ) / len(empties)

        actual = agent._chance_value(board, 0)
        self.assertAlmostEqual(actual, expected)

    def test_mcts_is_reproducible_with_same_seed(self):
        first = MCTSAgent(iterations=12, rollout_depth=5, seed=19)
        second = MCTSAgent(iterations=12, rollout_depth=5, seed=19)
        legal = valid_actions(self.board)
        self.assertEqual(
            first.choose_action(self.board, legal),
            second.choose_action(self.board, legal),
        )

    def test_mcts_resamples_spawn_when_revisiting_an_action(self):
        agent = MCTSAgent(iterations=12, rollout_depth=1, seed=19)
        before = self.board.copy()
        with patch.object(agent, "_rollout", return_value=0.0), patch.object(
            agent, "_move_and_spawn", wraps=agent._move_and_spawn
        ) as spawn:
            self.assertEqual(agent.choose_action(self.board, ("left",)), "left")
        root_outcomes = [
            call for call in spawn.call_args_list
            if np.array_equal(call.args[0], before)
        ]
        self.assertEqual(len(root_outcomes), agent.iterations)
        np.testing.assert_array_equal(self.board, before)


if __name__ == "__main__":
    unittest.main()


class TestPositionalExpectimax(unittest.TestCase):
    def test_terminal_penalty_and_orientation(self):
        from logic.search.heuristics import PositionalWeights, positional_scores
        stuck = np.array([[2,4,8], [4,8,2], [8,2,4]])
        ordered = np.array([[512,256,128], [16,32,64], [8,4,0]])
        scrambled = ordered.copy()
        scrambled[0,0], scrambled[1,1] = 32, 512
        scores = positional_scores(np.stack([stuck, ordered, np.rot90(ordered), scrambled]),
                                   PositionalWeights())
        self.assertLess(scores[0], 0)
        self.assertAlmostEqual(scores[1], scores[2])
        self.assertGreater(scores[1], scores[3])

    def test_vectorized_leaves_match_individual_spawns(self):
        from logic.search.heuristics import PositionalWeights
        for size in (3, 4, 5):
            board = np.zeros((size, size), dtype=int)
            board[0, 0] = 64
            agent = ExpectimaxAgent(positional=PositionalWeights())
            cells = np.argwhere(board == 0)
            expected = 0
            for row, col in cells:
                for tile, probability in ((2, .9), (4, .1)):
                    child = board.copy()
                    child[row, col] = tile
                    expected += probability * agent._player_value(child, 0) / len(cells)
            self.assertAlmostEqual(agent._chance_value(board, 0), expected)
