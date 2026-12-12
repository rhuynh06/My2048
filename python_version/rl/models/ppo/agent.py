"""Clipped Proximal Policy Optimization agent."""

from __future__ import annotations

import random
from collections.abc import Sequence

import torch
from torch.distributions import Categorical

from python_version.helpers.actor_critic import ActorCriticAgent, PolicyTransition


from python_version.rl.models.ppo.configs import CONFIG


class PPOAgent(ActorCriticAgent):
    def __init__(
        self,
        *,
        board_size: int = 4,
        gamma: float = CONFIG["gamma"],
        learning_rate: float = CONFIG["learning_rate"],
        entropy_coefficient: float = CONFIG["entropy_coefficient"],
        value_coefficient: float = CONFIG["value_coefficient"],
        clip_ratio: float = CONFIG["clip_ratio"],
        update_epochs: int = CONFIG["update_epochs"],
        minibatch_size: int = CONFIG["minibatch_size"],
        seed: int | None = None,
    ) -> None:
        if not 0.0 < clip_ratio < 1.0:
            raise ValueError("clip_ratio must be between 0 and 1")
        if update_epochs < 1 or minibatch_size < 1:
            raise ValueError("update_epochs and minibatch_size must be positive")
        super().__init__(
            board_size=board_size,
            gamma=gamma,
            learning_rate=learning_rate,
            entropy_coefficient=entropy_coefficient,
            value_coefficient=value_coefficient,
            seed=seed,
        )
        self.clip_ratio = clip_ratio
        self.update_epochs = update_epochs
        self.minibatch_size = minibatch_size
        self._random = random.Random(seed)

    def update(self, trajectory: Sequence[PolicyTransition]) -> float:
        states, actions, returns, advantages, masks, old_log_probabilities = (
            self._rollout_tensors(trajectory)
        )
        total_loss = 0.0
        update_count = 0
        for _ in range(self.update_epochs):
            indices = list(range(len(trajectory)))
            self._random.shuffle(indices)
            for start in range(0, len(indices), self.minibatch_size):
                batch = torch.tensor(
                    indices[start : start + self.minibatch_size], dtype=torch.long
                )
                logits, values = self.network(states[batch])
                distribution = Categorical(
                    logits=logits.masked_fill(~masks[batch], -1e9)
                )
                new_log_probabilities = distribution.log_prob(actions[batch])
                ratios = torch.exp(
                    new_log_probabilities - old_log_probabilities[batch]
                )
                unclipped = ratios * advantages[batch]
                clipped = torch.clamp(
                    ratios, 1.0 - self.clip_ratio, 1.0 + self.clip_ratio
                ) * advantages[batch]
                policy_loss = -torch.minimum(unclipped, clipped).mean()
                value_loss = torch.nn.functional.smooth_l1_loss(
                    values, returns[batch]
                )
                entropy = distribution.entropy().mean()
                loss = (
                    policy_loss
                    + self.value_coefficient * value_loss
                    - self.entropy_coefficient * entropy
                )
                self.optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(
                    self.network.parameters(), max_norm=0.5
                )
                self.optimizer.step()
                total_loss += float(loss.detach().item())
                update_count += 1
        return total_loss / update_count
