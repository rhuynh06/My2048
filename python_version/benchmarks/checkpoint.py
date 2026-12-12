"""Atomic episode-boundary snapshots, separate from inference weights."""

import numpy as np
import torch

from python_version.helpers.replay import PrioritizedReplayBuffer, Transition


def save(path, agent, settings, history, steps):
    state = dict(settings=settings, history=history, steps=steps,
                 optimizer=agent.optimizer.state_dict(), rng=torch.get_rng_state())
    if hasattr(agent, "_random"):
        state["random"] = agent._random.getstate()
    if hasattr(agent, "online"):
        replay = agent.replay
        items = replay._items
        # One-hot states and legal masks are lossless as bytes.
        state.update(online=agent.online.state_dict(), target=agent.target.state_dict(),
                     epsilon=agent.epsilon, beta=agent._per_beta,
                     cursor=replay._next_index, replay_rng=replay._random.getstate(),
                     transitions=[(t.action, t.reward, t.done) for t in items])
        for key in ("state", "next_state", "next_action_mask"):
            state[key] = torch.from_numpy(np.stack([getattr(t, key) for t in items]).astype(np.uint8))
        if isinstance(replay, PrioritizedReplayBuffer):
            state["priorities"] = torch.from_numpy(replay._priorities)
    else:
        state["network"] = agent.network.state_dict()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    torch.save(state, temporary)
    temporary.replace(path)


def restore(path, agent, settings):
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state["settings"] != settings:
        raise ValueError(f"Training settings differ from {path}")
    agent.optimizer.load_state_dict(state["optimizer"])
    if "random" in state:
        agent._random.setstate(state["random"])
    if "online" in state:
        agent.online.load_state_dict(state["online"])
        agent.target.load_state_dict(state["target"])
        agent.epsilon = state["epsilon"]
        agent._per_beta = state["beta"]
        replay = agent.replay
        replay._next_index = state["cursor"]
        replay._random.setstate(state["replay_rng"])
        boards = state["state"].numpy().astype(np.float32)
        following = state["next_state"].numpy().astype(np.float32)
        masks = state["next_action_mask"].numpy().astype(bool)
        replay._items = [
            Transition(boards[i], action, reward, following[i], done, masks[i])
            for i, (action, reward, done) in enumerate(state["transitions"])
        ]
        if "priorities" in state:
            replay._priorities[:] = state["priorities"].numpy()
    else:
        agent.network.load_state_dict(state["network"])
    torch.set_rng_state(state["rng"])
    return state["history"], state["steps"]
