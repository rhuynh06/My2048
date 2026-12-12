// Small helper functions
import type { Grid, Direction } from "../game/logic";

// Track the destination of each original tile while scoring the move.
export function moveRow(row: number[]) {
  const newRow = Array(row.length).fill(0) as number[];
  const destinations = new Map<number, number>();
  let score = 0;
  let target = -1;
  let canMerge = false;
  row.forEach((value, source) => {
    if (!value) return;
    if (canMerge && newRow[target] === value) {
      newRow[target] *= 2;
      score += newRow[target];
      canMerge = false;
    } else {
      newRow[++target] = value;
      canMerge = true;
    }
    destinations.set(source, target);
  });
  return { newRow, score, destinations };
}

// Compares 2 grids
export function gridsEqual(g1: Grid, g2: Grid): boolean {
  for (let i = 0; i < g1.length; i++) {
    for (let j = 0; j < g1.length; j++) {
      if (g1[i][j] !== g2[i][j]) return false;
    }
  }
  return true;
}

// letters to Direction
export function convert(moveLetter: string | null ): Direction | null {
  switch(moveLetter) {
    case 'a':
      return 'left';
    case 'w':
      return 'up';
    case 's':
      return 'down';
    case 'd':
      return 'right';
    default:
      console.warn("Unknown move letter:", moveLetter);
      return null;
  }
}

