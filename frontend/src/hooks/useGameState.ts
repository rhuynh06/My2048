import { useState } from "react";
import { getMaxTile } from "../game/logic";
import type { Direction, Slide } from "../game/logic";
import { startBoard, spawn, resolveMove, deleteTile, gameOver as isGameOver, type Board, type Mods } from "../game/mods";
import { useLocalStorage } from "./useLocalStorage";

const MAX_UNDO = 10;
export type Difficulty = "easy" | "medium" | "hard";
const difficultySizes = { easy: 5, medium: 4, hard: 3 };

const emptyRecords = { "ALL MANUAL": 0, "AI/HINT": 0, MODS: 0 };

export interface Statistics {
  games: number;
  wins: number;
  bestTile: number;
  recent: { score: number; moves: number; size: number; won: boolean }[];
}

interface Turn extends Board {
  multiplier: number;
  score: number;
  moves: number;
  continued: boolean;
}

function start(size: number, mods: Mods): Turn {
  return { ...startBoard(size, mods), multiplier: 1, score: 0, moves: 0, continued: false };
}

export function useGameState() {
  const [mods, setMods] = useLocalStorage<Mods>("mods", {});
  const [usedUndo, setUsedUndo] = useState(false);
  const [assisted, setAssisted] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [difficulty, setDifficultyState] = useState<Difficulty>("medium");
  const [turn, setTurn] = useState(() => start(difficultySizes.medium, mods));
  const { grid, score, moves, continued } = turn;
  const [recordsByDifficulty, setRecordsByDifficulty] = useLocalStorage("recordsByDifficulty", {
    easy: emptyRecords, medium: emptyRecords, hard: emptyRecords,
  });
  const records = recordsByDifficulty[difficulty];
  const category: keyof typeof records = usedUndo || Object.values(mods).some(Boolean) ? "MODS" : assisted ? "AI/HINT" : "ALL MANUAL";
  const highScore = records[category];
  const [stats, setStats] = useLocalStorage<Statistics>("gameStats", {
    games: 0, wins: 0, bestTile: 0, recent: [],
  });
  const [history, setHistory] = useState<{ turn: Turn; stats: Statistics }[]>([]);
  const [slides, setSlides] = useState<Slide[]>([]);
  const gameOver = isGameOver(turn, mods);
  const goal = difficulty === "hard" ? 512 : 2048;
  const hasWon = continued || getMaxTile(grid) >= goal;
  const shouldShowWinModal = hasWon && !continued;

  const saveTurn = (next: Turn, slides: Slide[]) => {
    setHistory([{ turn, stats }, ...history.slice(0, MAX_UNDO - 1)]);
    setSlides(slides);
    setTurn(next);
    setDeleting(false);
  };

  const removeTile = (id: number) => {
    const board = deleteTile(turn, id);
    if (board !== turn) saveTurn({ ...turn, ...board }, []);
  };

  const move = (dir: Direction, automatic = false) => {
    if (gameOver || shouldShowWinModal || (automatic && category === "MODS")) return;
    const result = resolveMove(turn, dir, mods);
    if (!result.moved) return;

    const next = {
      ...spawn(result, mods), multiplier: result.multiplier, score: score + result.scoreGained,
      moves: moves + 1, continued,
    };
    const maxTile = getMaxTile(next.grid);
    const won = hasWon || maxTile >= goal;
    const current = { score: next.score, moves: next.moves, size: grid.length, won };
    setStats({
      games: stats.games + Number(moves === 0),
      wins: stats.wins + Number(won && !hasWon),
      bestTile: Math.max(stats.bestTile, maxTile),
      recent: [current, ...stats.recent.slice(moves ? 1 : 0)].slice(0, 10),
    });
    saveTurn(next, result.slides);
    if (automatic) setAssisted(true);
    const record = automatic ? "AI/HINT" : category;
    if (next.score > records[record]) {
      setRecordsByDifficulty({
        ...recordsByDifficulty,
        [difficulty]: { ...records, [record]: next.score },
      });
    }
  };

  const reset = (mode: Difficulty, settings: Mods) => {
    setAssisted(false);
    setUsedUndo(false);
    setDeleting(false);
    setDifficultyState(mode);
    setTurn(start(difficultySizes[mode], settings));
    setHistory([]);
    setSlides([]);
  };

  const undo = () => {
    if (!history.length || gameOver || shouldShowWinModal) return;
    const [previous, ...rest] = history;
    setDeleting(false);
    setUsedUndo(true);
    setTurn(previous.turn);
    setStats(previous.stats);
    setHistory(rest);
    setSlides([]);
  };

  return {
    grid, score, highScore, moves, history, gameOver, goal, hasWon, difficulty, stats, slides,
    mods, records, category, usedUndo, setAssisted, deleting, setDeleting, removeTile,
    effects: turn.effects, multiplier: turn.multiplier, deleteAvailable: turn.deleteAvailable,
    move, restart: () => reset(difficulty, mods), undo,
    setDifficulty: (mode: Difficulty) => reset(mode, mods),
    toggleMod: (name: string) => {
      const settings = { ...mods, [name]: !mods[name] };
      setMods(settings);
      reset(difficulty, settings);
    },
    continueGame: () => setTurn({ ...turn, continued: true }),
    shouldShowWinModal,
    shouldShowGameOverModal: gameOver && !shouldShowWinModal,
  };
}
