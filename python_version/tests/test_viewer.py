import os
import unittest
from unittest.mock import patch

from python_version.helpers.evaluate import evaluate_agent
from python_version.search import GreedyAgent


class TestEvaluationPlayback(unittest.TestCase):
    def test_observing_does_not_change_seeded_results(self):
        frames = []
        factory = lambda seed: GreedyAgent(seed=seed)
        expected = evaluate_agent(factory, range(2))
        actual = evaluate_agent(factory, range(2),
                                observer=lambda frame: frames.append(frame) or True)
        self.assertEqual(actual, expected)
        self.assertEqual(len(frames), 2 + 2 * actual.average_moves)
        self.assertEqual(sum(f.finished for f in frames), 2)
        from python_version.game import is_game_over
        self.assertTrue(all(is_game_over(f.board) for f in frames if f.finished))

    def test_cancel_excludes_partial_game(self):
        result = evaluate_agent(lambda seed: GreedyAgent(seed=seed), range(3),
                                observer=lambda f: f.moves < 2)
        self.assertEqual(result.games, 0)

    def test_cancel_at_end_keeps_completed_game(self):
        result = evaluate_agent(lambda seed: GreedyAgent(seed=seed), range(3),
                                observer=lambda f: not f.finished)
        self.assertEqual(result.games, 1)
        self.assertGreater(result.average_moves, 2)

    def test_pygame_pause_step_speed_and_exit(self):
        with patch.dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy'):
            from python_version.helpers.viewer import evaluate_visual, load_pygame
            pygame = load_pygame()
            ticks = 0

            def events():
                nonlocal ticks
                ticks += 1
                keys = {1: pygame.K_SPACE, 10: pygame.K_RIGHT,
                        20: pygame.K_PLUS, 21: pygame.K_MINUS}
                if ticks in keys:
                    return [pygame.event.Event(pygame.KEYDOWN, key=keys[ticks])]
                if ticks == 40:
                    return [pygame.event.Event(pygame.QUIT)]
                return []

            decisions = []
            class CountingAgent(GreedyAgent):
                def choose_action(self, board, legal_actions):
                    decisions.append(1)
                    return super().choose_action(board, legal_actions)

            with patch.object(pygame.event, 'get', side_effect=events):
                result = evaluate_visual(lambda seed: CountingAgent(seed=seed),
                                         [1], speed=60)
            self.assertEqual(len(decisions), 1)
            self.assertEqual(result.games, 0)
            self.assertFalse(pygame.display.get_init())


if __name__ == '__main__':
    unittest.main()
