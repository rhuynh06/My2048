"""Reinforcement-learning agents for the shared 2048 environment."""

from python_version.rl.models.a2c import A2CAgent
from python_version.rl.models.dqn import DQNAgent
from python_version.rl.models.double_dqn import DoubleDQNAgent
from python_version.rl.models.per_dqn import PrioritizedDQNAgent
from python_version.rl.models.per_double_dqn import PrioritizedDoubleDQNAgent
from python_version.rl.models.ppo import PPOAgent

__all__ = [
    "A2CAgent",
    "DQNAgent",
    "DoubleDQNAgent",
    "PPOAgent",
    "PrioritizedDQNAgent",
    "PrioritizedDoubleDQNAgent",
]
