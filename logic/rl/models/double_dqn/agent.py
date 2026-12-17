"""DoubleDQNAgent using the shared DQN learning implementation."""

from logic.rl.models.dqn.agent import DQNAgent
from logic.rl.models.double_dqn.configs import CONFIG


class DoubleDQNAgent(DQNAgent):
    def __init__(self, **kwargs) -> None:
        options = {**CONFIG, **kwargs}
        options.update(double_dqn=True)
        super().__init__(**options)
