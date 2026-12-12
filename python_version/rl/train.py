"""Train supported value-based and policy-gradient agents."""

from __future__ import annotations

import argparse
import csv
from contextlib import ExitStack
from statistics import fmean
from tqdm import tqdm
from importlib import import_module

from python_version.benchmarks.checkpoint import restore, save
from dataclasses import replace
from pathlib import Path
from typing import TypeAlias

from python_version.game import Game2048
from python_version.rl.models.a2c import A2CAgent
from python_version.helpers.actor_critic import ActorCriticAgent
from python_version.rl.models.dqn import DQNAgent
from python_version.rl.models.double_dqn import DoubleDQNAgent
from python_version.rl.models.per_dqn import PrioritizedDQNAgent
from python_version.rl.models.per_double_dqn import PrioritizedDoubleDQNAgent
from python_version.rl.models.ppo import PPOAgent

ValueAgent: TypeAlias = DQNAgent
PolicyAgent: TypeAlias = ActorCriticAgent

SUPPORTED_AGENTS = (
    "dqn",
    "double-dqn",
    "per-dqn",
    "per-double-dqn",
    "a2c",
    "ppo",
)


def create_agent(agent_name: str, *, board_size: int, seed: int) -> ValueAgent | PolicyAgent:
    if agent_name == "dqn":
        return DQNAgent(board_size=board_size, seed=seed)
    if agent_name == "double-dqn":
        return DoubleDQNAgent(board_size=board_size, seed=seed)
    if agent_name == "per-dqn":
        return PrioritizedDQNAgent(board_size=board_size, seed=seed)
    if agent_name == "per-double-dqn":
        return PrioritizedDoubleDQNAgent(board_size=board_size, seed=seed)
    if agent_name == "a2c":
        return A2CAgent(board_size=board_size, seed=seed)
    if agent_name == "ppo":
        return PPOAgent(board_size=board_size, seed=seed)
    raise ValueError(f"Unknown agent: {agent_name}")


def train_agent(
    agent_name: str,
    *,
    episodes: int = 100,
    board_size: int = 4,
    seed: int = 0,
    checkpoint: Path | None = None,
    checkpoint_every: int = 50,
    log_path: Path | None = None,
    progress: bool = False,
) -> tuple[ValueAgent | PolicyAgent, list[dict[str, int | float]]]:
    if episodes < 1:
        raise ValueError("episodes must be positive")

    agent = create_agent(agent_name, board_size=board_size, seed=seed)
    history: list[dict[str, int | float]] = []
    global_step = 0

    if checkpoint is not None:
        if checkpoint_every < 1:
            raise ValueError("checkpoint_every must be positive")
        config = import_module(f"python_version.rl.models.{agent_name.replace('-', '_')}.configs")
        settings = (agent_name, board_size, seed, config.CONFIG)
        if checkpoint.exists():
            history, global_step = restore(checkpoint, agent, settings)
            if len(history) > episodes:
                raise ValueError("Checkpoint exceeds requested episode count")

    best_tile = 0
    for row in history:
        best_tile = max(best_tile, row["max_tile"])
        row["max_tile_ever"] = best_tile

    with ExitStack() as stack:
        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            stream = stack.enter_context(log_path.open("w", newline="", encoding="utf-8"))
            writer = csv.DictWriter(stream, ("episode", "score", "max_tile", "max_tile_ever", "moves", "loss", "epsilon"))
            writer.writeheader()
            # Rebuild from the checkpoint in case the CSV advanced past the last save.
            writer.writerows(history)
            stream.flush()
        if progress:
            bar = stack.enter_context(tqdm(total=episodes, initial=len(history),
                                           desc=agent_name, unit="ep", ncols=None,
                                           bar_format="{l_bar}{bar:10}| {n_fmt}/{total_fmt} "
                                                      "[{elapsed} ETA {remaining}]{postfix}"))

        for episode in range(len(history), episodes):
            env = Game2048(size=board_size, seed=seed + episode)
            board = env.board.copy()
            episode_loss = 0.0
            loss_updates = 0
            trajectory = []

            moves = 0
            while True:
                legal = env.legal_actions()
                if not legal:
                    break

                if isinstance(agent, DQNAgent):
                    action = agent.act(board, legal, explore=True)
                    next_board, reward, terminated, _ = env.step(action)
                    done = terminated
                    agent.remember(
                        board,
                        action,
                        reward,
                        next_board,
                        done,
                        env.legal_actions(),
                    )
                    loss = agent.train_step()
                    if loss is not None:
                        episode_loss += loss
                        loss_updates += 1
                    global_step += 1
                    if global_step % agent.target_update_interval == 0:
                        agent.update_target()
                else:
                    action, transition = agent.sample_action(board, legal)
                    next_board, reward, terminated, _ = env.step(action)
                    done = terminated
                    trajectory.append(
                        replace(transition, reward=float(reward), done=done)
                    )

                moves += 1
                board = next_board
                if done:
                    break

            if isinstance(agent, ActorCriticAgent) and trajectory:
                episode_loss = agent.update(trajectory)
                loss_updates = 1
            if isinstance(agent, DQNAgent):
                agent.epsilon = max(agent.epsilon_min, agent.epsilon * agent.epsilon_decay)

            best_tile = max(best_tile, int(env.board.max()))
            history.append(
                {
                    "episode": episode + 1,
                    "score": env.score,
                    "max_tile": int(env.board.max()),
                    "max_tile_ever": best_tile,
                    "moves": moves,
                    "loss": episode_loss / loss_updates if loss_updates else 0.0,
                    "epsilon": agent.epsilon if isinstance(agent, DQNAgent) else 0.0,
                }
            )

            if log_path is not None:
                writer.writerow(history[-1])
                stream.flush()
            if progress:
                recent = history[-25:]
                averages = {key: fmean(row[key] for row in recent)
                            for key in ("score", "max_tile", "moves", "loss")}
                bar.set_postfix_str(
                    f"avg{len(recent)} score={averages['score']:.0f} "
                    f"tile={averages['max_tile']:.0f} moves={averages['moves']:.0f} "
                    f"best_tile={best_tile} loss={averages['loss']:.3g}", refresh=False)
                bar.update()

            if checkpoint is not None and (len(history) % checkpoint_every == 0 or len(history) == episodes):
                save(checkpoint, agent, settings, history, global_step)


    if progress:
        print(f"{agent_name} max tile ever: {best_tile}")
    return agent, history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=(*SUPPORTED_AGENTS, "all"), default="dqn")
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--board-size", type=int, default=4)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--output",
        type=Path,
    )
    args = parser.parse_args()

    directory = args.output or Path("python_version/rl/outputs")
    if args.agent == "all" and (directory.is_file() or directory.suffix == ".pth"):
        parser.error("--output must be a directory for all agents")
    for name in SUPPORTED_AGENTS if args.agent == "all" else [args.agent]:
        output = directory / f"{name}.pth" if args.agent == "all" or not args.output else args.output
        print(f"Training {name}", flush=True)
        log_path = output.with_name(f"{output.stem}-history.csv")
        agent, _ = train_agent(
            name, log_path=log_path, progress=True,
            episodes=args.episodes,
            board_size=args.board_size,
            seed=args.seed,
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        agent.save(str(output))
        print(f"Saved history to {log_path}")
        print(f"Saved model to {output}")


if __name__ == "__main__":
    main()
