"""PrioritizedDQNAgent using the shared DQN learning implementation."""

from logic.rl.models.dqn.agent import DQNAgent
from logic.rl.models.per_dqn.configs import CONFIG


class PrioritizedDQNAgent(DQNAgent):
    def __init__(self, **kwargs) -> None:
        options = {**CONFIG, **kwargs}
        options.update(prioritized_replay=True)
        super().__init__(**options)
