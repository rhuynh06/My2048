import unittest
from dataclasses import replace
from unittest.mock import patch

import numpy as np

from python_version.game import Game2048
from python_version.rl import (
    A2CAgent,
    DQNAgent,
    DoubleDQNAgent,
    PPOAgent,
    PrioritizedDQNAgent,
    PrioritizedDoubleDQNAgent,
)
from python_version.helpers.replay import PrioritizedReplayBuffer, Transition
from python_version.rl.train import SUPPORTED_AGENTS, train_agent


class TestRLAgents(unittest.TestCase):
    def test_per_config_controls_learning_and_allows_overrides(self):
        from python_version.rl.models.per_double_dqn.configs import CONFIG

        with patch.dict(CONFIG, learning_rate=0.002, priority_alpha=0.8,
                        per_beta=0.7, batch_size=3):
            agent = PrioritizedDoubleDQNAgent(batch_size=2, seed=1)
        self.assertEqual(agent.batch_size, 2)
        self.assertEqual(agent.optimizer.param_groups[0]["lr"], 0.002)
        self.assertEqual(agent.replay.alpha, 0.8)
        self.assertEqual(agent._per_beta, 0.7)
        self.assertTrue(agent.double_dqn)

    def test_training_uses_configured_exploration_and_target_schedule(self):
        agent = DQNAgent(epsilon=0.8, epsilon_decay=0.5, epsilon_min=0.1,
                         target_update_interval=1, seed=1)
        with patch("python_version.rl.train.create_agent", return_value=agent), \
                patch.object(agent, "update_target") as update_target:
            _, history = train_agent("dqn", episodes=1, seed=1)
        self.assertEqual(update_target.call_count, history[0]["moves"])
        self.assertEqual(history[0]["epsilon"], 0.4)

    def test_value_agents_train_with_legal_action_masks(self):
        env = Game2048(seed=31)
        board = env.board.copy()
        legal = env.legal_actions()
        action = legal[0]
        next_board, reward, done, _ = env.step(action)
        next_legal = env.legal_actions()

        for agent_type in (
            DQNAgent,
            DoubleDQNAgent,
            PrioritizedDQNAgent,
            PrioritizedDoubleDQNAgent,
        ):
            with self.subTest(agent=agent_type.__name__):
                agent = agent_type(
                    batch_size=2, replay_capacity=8, seed=31
                )
                for _ in range(2):
                    agent.remember(
                        board, action, reward, next_board, done, next_legal
                    )
                loss = agent.train_step()
                self.assertIsNotNone(loss)
                if loss is None:
                    self.fail("agent returned no loss after receiving a full batch")
                self.assertTrue(np.isfinite(loss))

    def test_prioritized_replay_updates_and_returns_weights(self):
        replay = PrioritizedReplayBuffer(capacity=4, seed=8)
        transition = Transition(
            state=np.zeros(4),
            action=0,
            reward=1.0,
            next_state=np.ones(4),
            done=False,
            next_action_mask=np.array([True, False, False, False]),
        )
        replay.add(transition)
        replay.add(transition)
        batch, weights, indices = replay.sample(2, beta=0.5)
        self.assertEqual(len(batch), 2)
        self.assertTrue(np.all(np.isfinite(weights)))
        replay.update_priorities(indices, np.arange(1, 3, dtype=np.float64))

    def test_policy_gradient_agents_update_from_short_trajectory(self):
        env = Game2048(seed=37)
        board = env.board.copy()
        legal = env.legal_actions()

        for agent_type in (A2CAgent, PPOAgent):
            with self.subTest(agent=agent_type.__name__):
                agent = agent_type(seed=37)
                self.assertIn(agent.choose_action(board, legal), legal)
                action, transition = agent.sample_action(board, legal)
                next_board, reward, done, _ = env.step(action)
                completed = replace(transition, reward=float(reward), done=done)
                loss = agent.update([completed])
                self.assertTrue(np.isfinite(loss))
                self.assertEqual(next_board.shape, board.shape)

    def test_training_driver_runs_each_agent_variant(self):
        for agent_name in SUPPORTED_AGENTS:
            with self.subTest(agent=agent_name):
                agent, history = train_agent(
                    agent_name, episodes=1, seed=41
                )
                self.assertEqual(len(history), 1)
                self.assertIsNotNone(agent)


if __name__ == "__main__":
    unittest.main()
