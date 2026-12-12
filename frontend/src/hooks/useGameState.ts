import { useState } from "react";
import { initGrid, moveGrid, addRandomTile, isGameOver, getMaxTile } from "../game/logic";
import type { Direction, Grid, Slide } from "../game/logic";
import { useLocalStorage } from "./useLocalStorage";

const MAX_UNDO = 10;
export type Difficulty = "easy" | "medium" | "hard";
const difficultySizes = { easy: 5, medium: 4, hard: 3 };

export interface Statistics {
  games: number;
  wins: number;
  bestTile: number;
  recent: { score: number; moves: number; size: number; won: boolean }[];
}

interface Turn {
  grid: Grid;
  score: number;
  moves: number;
  continued: boolean;
}

function start(size: number): Turn {
  return { grid: initGrid(size, size), score: 0, moves: 0, continued: false };
}

export function useGameState() {
  const [difficulty, setDifficultyState] = useState<Difficulty>("medium");
  const [turn, setTurn] = useState(() => start(difficultySizes.medium));
  const { grid, score, moves, continued } = turn;
  const [highScore, setHighScore] = useLocalStorage("highscore", 0);
  const [stats, setStats] = useLocalStorage<Statistics>("gameStats", {
    games: 0, wins: 0, bestTile: 0, recent: [],
  });
  const [history, setHistory] = useState<{ turn: Turn; stats: Statistics }[]>([]);
  const [slides, setSlides] = useState<Slide[]>([]);
  const gameOver = isGameOver(grid);
  const hasWon = getMaxTile(grid) >= 2048;
  const shouldShowWinModal = hasWon && !continued;

  const move = (dir: Direction) => {
    if (gameOver || shouldShowWinModal) return;
    const result = moveGrid(grid, dir);
    if (!result.moved) return;

    const next = {
      grid: addRandomTile(result.newGrid), score: score + result.scoreGained,
      moves: moves + 1, continued,
    };
    const maxTile = getMaxTile(next.grid);
    const won = maxTile >= 2048;
    const current = { score: next.score, moves: next.moves, size: grid.length, won };
    setStats({
      games: stats.games + Number(moves === 0),
      wins: stats.wins + Number(won && !hasWon),
      bestTile: Math.max(stats.bestTile, maxTile),
      recent: [current, ...stats.recent.slice(moves ? 1 : 0)].slice(0, 10),
    });
    setHistory([{ turn, stats }, ...history.slice(0, MAX_UNDO - 1)]);
    setSlides(result.slides);
    setTurn(next);
    if (next.score > highScore) setHighScore(next.score);
  };

  const setDifficulty = (mode: Difficulty) => {
    setDifficultyState(mode);
    setTurn(start(difficultySizes[mode]));
    setHistory([]);
    setSlides([]);
  };

  const undo = () => {
    if (!history.length || gameOver || shouldShowWinModal) return;
    const [previous, ...rest] = history;
    setTurn(previous.turn);
    setStats(previous.stats);
    setHistory(rest);
    setSlides([]);
  };

  return {
    grid, score, highScore, moves, history, gameOver, hasWon, difficulty, stats, slides,
    move, restart: () => setDifficulty(difficulty), undo, setDifficulty,
    continueGame: () => setTurn({ ...turn, continued: true }),
    shouldShowWinModal,
    shouldShowGameOverModal: gameOver && !shouldShowWinModal,
  };
}
