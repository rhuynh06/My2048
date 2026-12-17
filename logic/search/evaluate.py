"""Evaluate search agents and train or load RL agents on shared seeds."""

import argparse
import sys
from pathlib import Path

from logic.game import target_tile
from logic.search import configs
from logic.helpers.evaluate import evaluate_agent
from logic.search import ExpectimaxAgent, GreedyAgent, MCTSAgent


def run(family="search"):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    if family == "search":
        parser.add_argument("--include-rl", action="store_true",
                            help="Include RL agents in the search evaluation")
        if "--include-rl" in sys.argv[1:]:
            family = "both"

    search = ("greedy", "expectimax", "mcts") if family != "rl" else ()
    rl = ()
    if family != "search":
        from logic.rl.train import SUPPORTED_AGENTS, create_agent, train_agent
        rl = SUPPORTED_AGENTS
    names = (*rl, *search)
    parser.add_argument("--agent", choices=(*names, "all"), required=family == "rl",
                        default="greedy" if family == "search" else "all")
    parser.add_argument("--games", type=int, default=10)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--size", "--board-size", type=int, default=4)
    parser.add_argument("--visual", action="store_true")
    parser.add_argument("--speed", type=float, default=5)
    if search:
        parser.add_argument("--depth", type=int, default=configs.EXPECTIMAX_DEPTH)
        parser.add_argument("--iterations", type=int, default=configs.MCTS_ITERATIONS)
        parser.add_argument("--rollout-depth", type=int, default=configs.MCTS_ROLLOUT_DEPTH)
    if rl:
        parser.add_argument("--model", type=Path, help="Weights file or directory for all agents")
        parser.add_argument("--episodes", type=int, default=100, help="Training episodes for missing weights")
    args = parser.parse_args()
    if args.games < 1 or args.size < 2 or (rl and args.episodes < 1):
        parser.error("Games and episodes must be positive and size at least 2")
    selected = names if args.agent == "all" else (args.agent,)
    directory = Path("logic/rl/outputs")
    if rl and args.agent == "all" and args.model:
        directory = args.model
        if not directory.is_dir():
            parser.error("--model must point to a weights directory for all agents")
        missing = [name for name in rl if not (directory / f"{name}.pth").is_file()]
        if missing:
            parser.error("Missing weights for " + ", ".join(missing))
    if args.agent in rl and not args.model:
        parser.error("Provide --model for a single RL agent")

    evaluator = evaluate_agent
    if args.visual:
        from logic.helpers.viewer import evaluate_visual
        evaluator = evaluate_visual

    for name in selected:
        print(f"\n{name}", flush=True)
        if name in rl:
            path = directory / f"{name}.pth" if args.agent == "all" else args.model
            if not path.exists() and args.agent == "all" and not args.model:
                print(f"Training {name} for {args.episodes} episodes", flush=True)
                agent, _ = train_agent(name, episodes=args.episodes, board_size=args.size,
                                       seed=args.seed + args.games, progress=True,
                                       log_path=directory / f"{name}-history.csv")
                path.parent.mkdir(parents=True, exist_ok=True)
                agent.save(str(path))
            else:
                print(f"Loading {path}")
                agent = create_agent(name, board_size=args.size, seed=args.seed)
                agent.load(str(path))
            # RL inference is deterministic and carries no game state.
            factory = lambda seed: agent
        elif name == "greedy":
            factory = lambda seed: GreedyAgent(seed=seed)
        elif name == "expectimax":
            factory = lambda seed: ExpectimaxAgent(depth=args.depth, seed=seed)
        else:
            factory = lambda seed: MCTSAgent(iterations=args.iterations,
                                            rollout_depth=args.rollout_depth, seed=seed)
        options = dict(title=name, speed=args.speed) if args.visual else {}
        result = evaluator(factory, range(args.seed, args.seed + args.games),
                           size=args.size, **options)
        print(f"games: {result.games}")
        print(f"{target_tile(args.size)} win rate: {result.win_rate:.1%}")
        print(f"average score: {result.average_score:.1f}")
        print(f"average max tile: {result.average_max_tile:.1f}")
        print(f"max tile ever: {result.max_tile_ever}")
        print(f"average moves: {result.average_moves:.1f}")
        if result.games < args.games:
            break


def main() -> None:
    run("search")


if __name__ == "__main__":
    main()
