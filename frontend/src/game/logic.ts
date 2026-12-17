// Pure game logic functions (move, merge, spawn)
import { moveRow, gridsEqual } from "../utils/helpers";

export type Direction = 'up' | 'down' | 'left' | 'right';
export type Grid = number[][];

export function initGrid(rows: number = 4, cols: number = 4): Grid {
  const grid = Array.from({ length: rows }, () =>
    Array.from({ length: cols }, () => 0) // empty row x col
  );
  return addRandomTile(addRandomTile(grid)); // add 2 random tiles
}

export function addRandomTile(grid: Grid): Grid {
  return spawnTile(grid).grid;
}

export function spawnTile(grid: Grid) {
    const size = grid.length;
    const emptyCells = [];

    // Get empty cells
    for (let i = 0; i < size; i++) {
        for (let j = 0; j < size; j++) {
            if (grid[i][j] == 0) emptyCells.push([i, j]);
        }
    }

    // No empty cells -> No changes
    if (emptyCells.length == 0) return { grid, id: -1 };

    // Randomly pick from empty cells
    const [row, col] = emptyCells[Math.floor(Math.random() * emptyCells.length)];

    // 90% Chance 2, 10% Chance 4
    const newValue = Math.random() < 0.9 ? 2 : 4

    // Clone to avoid mutation
    const newGrid = grid.map(row => row.slice());
    newGrid[row][col] = newValue;
    return { grid: newGrid, id: row * size + col };
}

export type Slide = { from: number; to: number; value: number };

export function lineCells(size: number, direction: Direction, i: number) {
  const vertical = direction === "up" || direction === "down";
  const reverse = direction === "right" || direction === "down";
  return Array.from({ length: size }, (_, offset) => {
    const j = reverse ? size - 1 - offset : offset;
    return vertical ? j * size + i : i * size + j;
  });
}

export function moveGrid(grid: Grid, direction: Direction) {
  const size = grid.length;
  const newGrid = grid.map(row => [...row]);
  const slides: Slide[] = [];
  let scoreGained = 0;

  for (let i = 0; i < size; i++) {
    const cells = lineCells(size, direction, i);
    const line = cells.map(id => grid[Math.floor(id / size)][id % size]);
    const { newRow, score, destinations } = moveRow(line);
    scoreGained += score;
    cells.forEach((id, j) => {
      newGrid[Math.floor(id / size)][id % size] = newRow[j];
    });
    destinations.forEach((target, source) => {
      slides.push({ from: cells[source], to: cells[target], value: line[source] });
    });
  }
  return { newGrid, scoreGained, moved: !gridsEqual(grid, newGrid), slides };
}

export function isGameOver(grid: Grid): boolean {
    const size = grid.length;

    // If any cell empty, not over (FALSE)
    for (let i = 0; i < size; i++) {
        for (let j = 0; j < size; j++) {
            if (grid[i][j] == 0) return false;
        }
    }

    // Check for possible moves
    for (let i = 0; i < size; i++) {
        for (let j = 0; j < size; j++) {
            // Horizontally
            if (j < size - 1 && grid[i][j] === grid[i][j + 1]) return false;
            // Vertically
            if (i < size - 1 && grid[i][j] === grid[i + 1][j]) return false;
        }
    }

    return true;
}

export function getMaxTile(grid: Grid): number {
  return Math.max(...grid.flat());
}