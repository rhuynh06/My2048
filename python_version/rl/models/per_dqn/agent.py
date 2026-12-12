"""PrioritizedDQNAgent using the shared DQN learning implementation."""

from python_version.rl.models.dqn.agent import DQNAgent
from python_version.rl.models.per_dqn.configs import CONFIG


class PrioritizedDQNAgent(DQNAgent):
    def __init__(self, **kwargs) -> None:
        options = {**CONFIG, **kwargs}
        options.update(prioritized_replay=True)
        super().__init__(**options)
