"""PrioritizedDoubleDQNAgent using the shared DQN learning implementation."""

from python_version.rl.models.dqn.agent import DQNAgent
from python_version.rl.models.per_double_dqn.configs import CONFIG


class PrioritizedDoubleDQNAgent(DQNAgent):
    def __init__(self, **kwargs) -> None:
        options = {**CONFIG, **kwargs}
        options.update(prioritized_replay=True, double_dqn=True)
        super().__init__(**options)
