"""Reinforcement-learning agents for the shared 2048 environment."""

from logic.rl.models.a2c import A2CAgent
from logic.rl.models.dqn import DQNAgent
from logic.rl.models.double_dqn import DoubleDQNAgent
from logic.rl.models.per_dqn import PrioritizedDQNAgent
from logic.rl.models.per_double_dqn import PrioritizedDoubleDQNAgent
from logic.rl.models.ppo import PPOAgent

__all__ = [
    "A2CAgent",
    "DQNAgent",
    "DoubleDQNAgent",
    "PPOAgent",
    "PrioritizedDQNAgent",
    "PrioritizedDoubleDQNAgent",
]
