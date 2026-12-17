import { moveGrid, type Direction, type Grid } from "../game/logic";

export const directions: Direction[] = ["up", "left", "down", "right"];
export type Evaluate = (grid: Grid) => number;

function halfLookup() {
  return Float32Array.from({length: 65536}, (_, bits) => {
    const exponent = (bits >> 10) & 31;
    const fraction = bits & 1023;
    const magnitude = exponent ? (1024 + fraction) * 2 ** (exponent - 25) : fraction * 2 ** -24;
    return bits & 0x8000 ? -magnitude : magnitude;
  });
}

let lookup: Float32Array | undefined;

export function loadModel(buffer: ArrayBuffer, size = 4): Evaluate {
  if (![3, 4, 5].includes(size) || buffer.byteLength !== 168 + 4 * 16 ** 5 * 2 ||
      new TextDecoder().decode(new Uint8Array(buffer, 0, 8)) !== `NT${size}x5h1\0`) {
    throw Error("Invalid Float16 model");
  }
  const patterns = new Uint8Array(buffer, 8, 160);
  const weights = new Uint16Array(buffer, 168);
  if (patterns.some(p => p >= size * size) || weights.some(w => (w & 0x7c00) === 0x7c00)) {
    throw Error("Invalid tables");
  }
  const decode = lookup ??= halfLookup();
  return evaluator(patterns, index => decode[weights[index]]);
}

export function evaluator(patterns: Uint8Array, weight: (index: number) => number): Evaluate {
  return grid => {
    const tiles = grid.flat().map(x => x ? Math.min(15, Math.log2(x)) : 0);
    let value = 0;
    for (let i = 0; i < 32; i++) {
      let index = i >> 3;
      for (let j = 0; j < 5; j++) index = index * 16 + tiles[patterns[5 * i + j]];
      value = Math.fround(value + weight(index));
    }
    return value;
  };
}

const paths = new Map<number, number[][]>();
function snakePaths(n: number) {
  if (!paths.has(n)) {
    const all = Array.from({length: 8}, (_, orientation) =>
      Array.from({length: n*n}, (_, id) => {
        let r = Math.floor(id / n), c = id % n;
        if (orientation & 1) [r, c] = [c, r];
        if (orientation & 2) r = n - 1 - r;
        if (orientation & 4) c = n - 1 - c;
        return .8 ** (r*n + (r % 2 ? n - 1 - c : c));
      }));
    paths.set(n, all);
  }
  return paths.get(n)!;
}

function positional(grid: Grid) {
  const n = grid.length, flat = grid.flat(), peak = Math.max(...flat);
  const corner = [0, n-1, n*n-n, n*n-1].some(id => flat[id] === peak);
  let empty = 0, pairs = 0;
  for (let id = 0; id < flat.length; id++) {
    const tile = flat[id];
    if (!tile) { empty++; continue; }
    if (id % n !== n-1 && flat[id+1] === tile) pairs++;
    if (flat[id+n] === tile) pairs++;
  }
  const snake = Math.max(...snakePaths(n).map(path =>
    path.reduce((sum, w, i) => sum + w * flat[i], 0)));
  return snake + (corner ? .1 * peak : 0) + 4 * empty + 2 * pairs - (empty || pairs ? 0 : 1e9);
}

function expected(after: Grid) {
  let score = 0, count = 0;
  for (const row of after) {
    for (let i = 0; i < row.length; i++) {
      if (row[i]) continue;
      row[i] = 2;
      score += .9 * positional(after);
      row[i] = 4;
      score += .1 * positional(after);
      row[i] = 0;
      count++;
    }
  }
  return count ? score / count : positional(after);
}

export function choose(grid: Grid, model?: Evaluate): Direction | null {
  let best = -Infinity, action: Direction | null = null;
  for (const direction of directions) {
    const { moved, newGrid, scoreGained } = moveGrid(grid, direction);
    if (!moved) continue;
    const score = model
      ? Math.fround(scoreGained + model(newGrid)) : expected(newGrid);
    if (score > best) {
      best = score;
      action = direction;
    }
  }
  return action;
}
