"""DQN and Double DQN agents with optional prioritized replay."""

from __future__ import annotations

import random
from collections.abc import Sequence

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torch.optim import Adam

from python_version.game import ACTIONS, STATE_CHANNELS, Action, encode_board
from python_version.helpers.replay import (
    PrioritizedReplayBuffer,
    ReplayBuffer,
    Transition,
)


from python_version.rl.models.dqn.configs import CONFIG


class QNetwork(nn.Module):
    def __init__(self, board_size: int = 4) -> None:
        super().__init__()
        state_size = board_size * board_size * STATE_CHANNELS
        self.layers = nn.Sequential(
            nn.Linear(state_size, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(ACTIONS)),
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.layers(state)


class DQNAgent:
    def __init__(
        self,
        *,
        board_size: int = 4,
        gamma: float = CONFIG["gamma"],
        learning_rate: float = CONFIG["learning_rate"],
        batch_size: int = CONFIG["batch_size"],
        replay_capacity: int = CONFIG["replay_capacity"],
        epsilon: float = CONFIG["epsilon"],
        seed: int | None = None,
        prioritized_replay: bool = False,
        double_dqn: bool = False,
        epsilon_min: float = CONFIG["epsilon_min"],
        epsilon_decay: float = CONFIG["epsilon_decay"],
        target_update_interval: int = CONFIG["target_update_interval"],
        priority_alpha: float = 0.6,
        priority_epsilon: float = 1e-5,
        per_beta: float = 0.4,
        per_beta_increment: float = 1e-4,
    ) -> None:
        if target_update_interval < 1:
            raise ValueError("target_update_interval must be positive")
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.target_update_interval = target_update_interval
        self.per_beta_increment = per_beta_increment
        self.board_size = board_size
        self.gamma = gamma
        self.batch_size = batch_size
        self.epsilon = epsilon
        self.double_dqn = double_dqn
        self._random = random.Random(seed)
        if seed is not None:
            torch.manual_seed(seed)
        self.online = QNetwork(board_size)
        self.target = QNetwork(board_size)
        self.target.load_state_dict(self.online.state_dict())
        self.optimizer = Adam(self.online.parameters(), lr=learning_rate)
        self.replay: ReplayBuffer = (
            PrioritizedReplayBuffer(
                replay_capacity, alpha=priority_alpha, epsilon=priority_epsilon, seed=seed
            )
            if prioritized_replay
            else ReplayBuffer(replay_capacity, seed=seed)
        )
        self._per_beta = per_beta

    def choose_action(
        self, board: np.ndarray, legal_actions: Sequence[Action]
    ) -> Action:
        return self.act(board, legal_actions, explore=False)

    def act(
        self,
        board: np.ndarray,
        legal_actions: Sequence[Action],
        *,
        explore: bool = True,
    ) -> Action:
        if not legal_actions:
            raise ValueError("Cannot choose an action from a terminal board")
        if explore and self._random.random() < self.epsilon:
            return self._random.choice(list(legal_actions))

        with torch.no_grad():
            state = torch.as_tensor(encode_board(board)).unsqueeze(0)
            values = self.online(state)[0]
            legal_indices = [ACTIONS.index(action) for action in legal_actions]
            best_index = max(legal_indices, key=lambda index: values[index].item())
        return ACTIONS[best_index]

    def remember(
        self,
        state: np.ndarray,
        action: Action,
        reward: float,
        next_state: np.ndarray,
        done: bool,
        next_legal_actions: Sequence[Action],
    ) -> None:
        action_mask = np.zeros(len(ACTIONS), dtype=np.bool_)
        for legal_action in next_legal_actions:
            action_mask[ACTIONS.index(legal_action)] = True
        self.replay.add(
            Transition(
                state=encode_board(state),
                action=ACTIONS.index(action),
                reward=reward,
                next_state=encode_board(next_state),
                done=done,
                next_action_mask=action_mask,
            )
        )

    def train_step(self) -> float | None:
        if len(self.replay) < self.batch_size:
            return None
        transitions, weights, indices = self.replay.sample(
            self.batch_size, beta=self._per_beta
        )
        states = torch.as_tensor(np.stack([item.state for item in transitions]))
        actions = torch.tensor([item.action for item in transitions], dtype=torch.long)
        rewards = torch.tensor([item.reward for item in transitions])
        next_states = torch.as_tensor(
            np.stack([item.next_state for item in transitions])
        )
        dones = torch.tensor([item.done for item in transitions], dtype=torch.float32)
        next_masks = torch.as_tensor(
            np.stack([item.next_action_mask for item in transitions])
        )
        importance_weights = torch.as_tensor(weights)

        current_q = self.online(states).gather(1, actions.unsqueeze(1)).squeeze(1)
        with torch.no_grad():
            target_q_values = self.target(next_states)
            if self.double_dqn:
                online_q_values = self.online(next_states).masked_fill(
                    ~next_masks, -torch.inf
                )
                next_actions = online_q_values.argmax(dim=1, keepdim=True)
                next_q = target_q_values.gather(1, next_actions).squeeze(1)
            else:
                next_q = target_q_values.masked_fill(~next_masks, -torch.inf).max(
                    dim=1
                ).values
            next_q = torch.where(dones.bool(), torch.zeros_like(next_q), next_q)
            targets = rewards + self.gamma * next_q

        td_errors = targets - current_q
        per_item_loss = F.smooth_l1_loss(current_q, targets, reduction="none")
        loss = (per_item_loss * importance_weights).mean()
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        self.replay.update_priorities(
            indices, td_errors.detach().abs().cpu().numpy()
        )
        if isinstance(self.replay, PrioritizedReplayBuffer):
            self._per_beta = min(1.0, self._per_beta + self.per_beta_increment)
        return float(loss.detach().item())

    def update_target(self) -> None:
        self.target.load_state_dict(self.online.state_dict())

    def save(self, path: str) -> None:
        torch.save(self.online.state_dict(), path)

    def load(self, path: str) -> None:
        self.online.load_state_dict(
            torch.load(path, map_location="cpu", weights_only=True)
        )
        self.update_target()

