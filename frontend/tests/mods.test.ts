import { expect, it, vi } from "vitest";
import { deleteTile, gameOver, resolveMove, spawn, startBoard, type Board, type Effects } from "../src/game/mods";

function board(row: number[], effects: Effects = {}): Board {
  const grid = [row, ...row.slice(1).map(() => row.map(() => 0))];
  return { grid, effects, chain: 0, deleteAvailable: false };
}

it("clears the centered blast after all merges without scoring destroyed tiles", () => {
  const start = board([2,4,8,16], { 6: "bomb", 8: 2 });
  start.grid[1] = [8,2,2,0];
  start.grid[2] = [4,8,8,0];
  const next = resolveMove(start, "left", { bomb: true, frozen: true });
  expect(next.grid).toEqual(board([0,0,0,16]).grid);
  expect(next.effects).toEqual({});
  expect(next.scoreGained).toBe(20);
});

it("multiplies simultaneous merges and caps stacked bonuses", () => {
  const start = board([2,2,4,4]);
  const combo = resolveMove(start, "left", { combo: true });
  expect(combo.grid).toEqual(board([4,8,0,0]).grid);
  expect(combo.scoreGained).toBe(24);
  expect(resolveMove({ ...start, chain: 6 }, "left", { combo: true, chain: true }).scoreGained).toBe(120);
});

it("resets Chain only after a legal non-scoring slide", () => {
  const mods = { chain: true };
  let current = board([2,2,4,8,16]);
  for (const points of [4,16,48]) {
    const next = resolveMove(current, "left", mods);
    expect(next.scoreGained).toBe(points);
    current = next;
  }
  expect(current.grid[0]).toEqual([16,16,0,0,0]);
  const down = resolveMove(current, "down", mods);
  expect(resolveMove(down, "left", mods).scoreGained).toBe(32);
});

it("spends one Delete without sliding, spawning or changing Chain", () => {
  const start = { ...board([8,2,8,0], { 1: "bomb" }), deleteAvailable: true, chain: 2 };
  const next = deleteTile(start, 1);
  expect(next).toEqual({ ...board([8,0,8,0]), chain: 2 });
  expect(deleteTile(next, 0)).toEqual(next);
});

it("blocks movement through Frozen until three legal slides", () => {
  const mods = { frozen: true };
  const left = resolveMove(board([0,2,4,4], { 2: 3 }), "left", mods);
  expect(left.grid[0]).toEqual([2,0,4,4]);
  expect(left.scoreGained).toBe(0);
  expect(left.effects).toEqual({ 2: 2 });
  expect(resolveMove(left, "left", mods)).toMatchObject({ moved: false, effects: { 2: 2 } });
  const right = resolveMove(left, "right", mods);
  expect(resolveMove(right, "left", mods).effects).toEqual({});
});

it.each([[2,4],[4,8]])("collapses Quantum with %i", (value, points) => {
  const next = resolveMove(board([2,value,0], { 0: "quantum" }), "left", { quantum: true });
  expect(next.grid[0]).toEqual([points,0,0]);
  expect(next.effects).toEqual({});
  expect(next.scoreGained).toBe(points);
});

it("matches the highest shared value and clips corner blasts", () => {
  const start = board([2,2,8], { 0: "quantum", 1: "quantum", 3: "bomb" });
  start.grid[1] = [4,4,0];
  start.grid[2] = [2,4,8];
  const next = resolveMove(start, "up", { quantum: true, bomb: true });
  expect(next.scoreGained).toBe(32);
  expect(next.grid).toEqual([[0,0,16],[0,0,0],[0,0,0]]);
  expect(resolveMove(board([2,2,8], { 0: "quantum", 1: "quantum" }), "left", { quantum: true }).scoreGained).toBe(8);
});

it("accepts Quantum and Delete escapes on a full board", () => {
  const full = board([2,4,8]);
  full.grid[1] = [4,8,2];
  full.grid[2] = [8,2,4];
  expect(gameOver(full, {})).toBe(true);
  expect(gameOver({ ...full, effects: { 0: "quantum" } }, { quantum: true })).toBe(false);
  expect(gameOver({ ...full, deleteAvailable: true }, { delete: true })).toBe(false);
});

it.each([3,4,5])("keeps classic merges on a %i-wide board", size => {
  const next = resolveMove(board(Array(size).fill(2)), "right", {});
  expect(next.scoreGained).toBe(4 * Math.floor(size / 2));
  expect(next.grid[0].at(-1)).toBe(4);
});

it("leaves a playable tile when both opening rolls or a lone spawn would freeze", () => {
  const random = vi.spyOn(Math, "random").mockReturnValue(0);
  try {
    const mods = { frozen: true };
    const opening = startBoard(4, mods);
    expect(opening.effects).toEqual({ 1: 3 });
    expect(gameOver(opening, mods)).toBe(false);
    const refill = spawn(board([0,0,0]), mods);
    expect(refill.effects).toEqual({});
    expect(gameOver(refill, mods)).toBe(false);
  } finally {
    random.mockRestore();
  }
});
