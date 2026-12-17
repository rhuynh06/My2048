import { initGrid, isGameOver, lineCells, moveGrid, spawnTile } from "./logic";
import type { Direction, Grid, Slide } from "./logic";

export type Mods = Record<string, boolean>;
export type Effects = Partial<Record<number, "bomb" | "quantum" | 1 | 2 | 3>>;
export type Board = {
  grid: Grid;
  effects: Effects;
  chain: number;
  deleteAvailable: boolean;
};

export function startBoard(size: number, mods: Mods): Board {
  if (!mods.bomb && !mods.frozen && !mods.quantum) {
    return { grid: initGrid(size, size), effects: {}, chain: 0, deleteAvailable: !!mods.delete };
  }
  const grid = Array.from({ length: size }, () => Array<number>(size).fill(0));
  const board = { grid, effects: {}, chain: 0, deleteAvailable: !!mods.delete };
  const first = spawn(board, mods, true);
  const opening = spawn(first, mods);
  if (Object.values(opening.effects).filter(effect => effect === 3).length === 2) {
    delete opening.effects[Number(Object.keys(first.effects)[0])];
  }
  return opening;
}

export function spawn(board: Board, mods: Mods, opening = false): Board {
  const { grid, id } = spawnTile(board.grid);
  if (id < 0) return board;
  const choices: Effects[number][] = [];
  if (mods.bomb) choices.push("bomb");
  if (mods.frozen) choices.push(3);
  if (mods.quantum) choices.push("quantum");
  const effect = choices.length ? choices[Math.floor(Math.random() * 10)] : undefined;
  if (!opening && effect === 3 && !board.grid.some(row => row.some(Boolean))) {
    return { ...board, grid };
  }
  return { ...board, grid, effects: effect ? { ...board.effects, [id]: effect } : board.effects };
}

export function deleteTile(board: Board, id: number): Board {
  const size = board.grid.length;
  const row = Math.floor(id / size);
  if (!board.deleteAvailable || !board.grid[row]?.[id % size]) return board;
  const grid = board.grid.map(line => line.slice());
  const effects = { ...board.effects };
  grid[row][id % size] = 0;
  delete effects[id];
  return { ...board, grid, effects, deleteAvailable: false };
}

function match(a: number, b: number, first: Effects[number], second: Effects[number]) {
  if (a === b) return first === "quantum" && second === "quantum" ? a * 2 : a;
  if (first === "quantum" && a * 2 === b) return b;
  if (second === "quantum" && b * 2 === a) return a;
  return 0;
}

function moveSpecial(board: Board, direction: Direction) {
  const size = board.grid.length;
  const values = board.grid.flat();
  const out = values.map(() => 0);
  const effects: Effects = {};
  const slides: Slide[] = [];
  const blasts: number[] = [];
  let scoreGained = 0;
  for (let i = 0; i < size; i++) {
    const cells = lineCells(size, direction, i);
    let next = 0;
    let pending: number | undefined;
    for (const [index, from] of cells.entries()) {
      const value = values[from];
      if (!value) continue;
      const effect = board.effects[from];
      if (typeof effect === "number") {
        out[from] = value;
        if (effect > 1) effects[from] = effect === 3 ? 2 : 1;
        next = index + 1;
        pending = undefined;
        slides.push({ from, to: from, value });
        continue;
      }
      const shared = pending === undefined ? 0 : match(out[pending], value, effects[pending], effect);
      if (pending !== undefined && shared) {
        out[pending] = shared * 2;
        scoreGained += shared * 2;
        if (effect === "bomb" || effects[pending] === "bomb") blasts.push(pending);
        delete effects[pending];
        slides.push({ from, to: pending, value });
        pending = undefined;
      } else {
        pending = cells[next++];
        out[pending] = value;
        if (effect) effects[pending] = effect;
        slides.push({ from, to: pending, value });
      }
    }
  }
  for (const center of blasts) {
    for (let id = 0; id < out.length; id++) {
      if (Math.abs(Math.floor(id / size) - Math.floor(center / size)) > 1 ||
          Math.abs(id % size - center % size) > 1) continue;
      out[id] = 0;
      delete effects[id];
    }
  }
  const newGrid = board.grid.map((_, i) => out.slice(i * size, (i + 1) * size));
  return { newGrid, effects, slides, scoreGained, moved: slides.some(s => s.from !== s.to) };
}

export function resolveMove(board: Board, dir: Direction, mods: Mods) {
  const result = Object.keys(board.effects).length
    ? moveSpecial(board, dir)
    : { ...moveGrid(board.grid, dir), effects: board.effects };
  const { slides, scoreGained, moved } = result;
  if (!moved) return { ...board, slides: [], scoreGained: 0, moved, multiplier: 1 };
  const chain = mods.chain && scoreGained ? board.chain + 1 : 0;
  const merges = mods.combo ? slides.length - new Set(slides.map(s => s.to)).size : 0;
  const multiplier = Math.min(10, (merges || 1) * (chain || 1));
  return {
    grid: result.newGrid, effects: result.effects, deleteAvailable: board.deleteAvailable,
    chain, moved, slides, scoreGained: scoreGained * multiplier, multiplier,
  };
}

const directions: Direction[] = ["left", "right", "up", "down"];

export function gameOver(board: Board, mods: Mods) {
  if (board.deleteAvailable && board.grid.some(row => row.some(Boolean))) return false;
  if (!Object.keys(board.effects).length && board.grid.some(row => row.some(Boolean))) {
    return isGameOver(board.grid);
  }
  return !directions.some(dir => resolveMove(board, dir, mods).moved);
}
