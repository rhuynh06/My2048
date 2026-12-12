"""Advantage actor-critic policy-gradient agent."""

from __future__ import annotations

from collections.abc import Sequence

import torch
from torch.distributions import Categorical

from python_version.helpers.actor_critic import ActorCriticAgent, PolicyTransition


from python_version.rl.models.a2c.configs import CONFIG


class A2CAgent(ActorCriticAgent):
    def __init__(self, **kwargs) -> None:
        super().__init__(**{**CONFIG, **kwargs})

    def update(self, trajectory: Sequence[PolicyTransition]) -> float:
        states, actions, returns, advantages, masks, _ = self._rollout_tensors(
            trajectory
        )
        logits, values = self.network(states)
        distribution = Categorical(logits=logits.masked_fill(~masks, -1e9))
        policy_loss = -(
            distribution.log_prob(actions) * advantages.detach()
        ).mean()
        value_loss = torch.nn.functional.smooth_l1_loss(values, returns)
        entropy = distribution.entropy().mean()
        loss = (
            policy_loss
            + self.value_coefficient * value_loss
            - self.entropy_coefficient * entropy
        )
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.network.parameters(), max_norm=0.5)
        self.optimizer.step()
        return float(loss.detach().item())
