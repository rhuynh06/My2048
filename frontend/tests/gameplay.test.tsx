// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, renderHook, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import * as logic from "../src/game/logic";
import * as mods from "../src/game/mods";
import { useGameState } from "../src/hooks/useGameState";
import App from "../src/App";
import { getBestMoveFromAI } from "../src/utils/api";

vi.mock("../src/utils/api", () => ({ getBestMoveFromAI: vi.fn() }));
const request = vi.mocked(getBestMoveFromAI);

afterEach(() => {
  cleanup();
  request.mockReset();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  localStorage.clear();
});

it("merges each tile once and scores both pairs without mutating the board", () => {
  const board = [[2,2,2,2], [2,2,4,0], [0,0,0,0], [0,0,0,0]];
  const result = logic.moveGrid(board, "left");
  expect(result.newGrid.slice(0, 2)).toEqual([[4,4,0,0], [4,4,0,0]]);
  expect(result.scoreGained).toBe(12);
  expect(board[0]).toEqual([2,2,2,2]);
  expect(result.slides.map(s => s.to)).toEqual([0,0,1,1,4,4,5]);
});

it.each([3,4,5])("maps slide sources to the correct edge on a %ix board", size => {
  const board = Array.from({length: size}, () => Array(size).fill(0));
  board[1][1] = 4;
  const targets = {up: 1, down: size*(size-1)+1, left: size, right: size*2-1};
  for (const dir of Object.keys(targets) as logic.Direction[]) {
    const { newGrid, slides } = logic.moveGrid(board, dir);
    expect(slides).toEqual([{from: size+1, to: targets[dir], value: 4}]);
    expect(newGrid.flat()[targets[dir]]).toBe(4);
  }
});

it("spawns only in empty cells and respects the 90/10 boundary", () => {
  const board = [[2,0],[4,8]];
  const random = vi.spyOn(Math, "random").mockReturnValueOnce(0).mockReturnValueOnce(.899);
  expect(logic.addRandomTile(board)[0][1]).toBe(2);
  random.mockReturnValueOnce(0).mockReturnValueOnce(.9);
  expect(logic.addRandomTile(board)[0][1]).toBe(4);
  expect(board[0][1]).toBe(0);
});

it("ignores invalid moves and restores the full turn on undo", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const {result} = renderHook(useGameState);
  const before = result.current.grid;
  act(() => result.current.move("up"));
  expect(result.current.grid).toBe(before);
  expect(result.current.stats.games).toBe(0);
  act(() => result.current.move("left"));
  expect(result.current.score).toBe(4);
  expect(result.current.stats.games).toBe(1);
  act(() => result.current.undo());
  expect(result.current).toMatchObject({grid: before, score: 0, moves: 0, highScore: 0, category: "MODS"});
  expect(result.current.records["ALL MANUAL"]).toBe(4);
  expect(result.current.stats.games).toBe(0);
  expect(result.current.slides).toEqual([]);
});

it("counts one win and shows game over after continuing a final winning merge", () => {
  vi.spyOn(mods, "startBoard").mockReturnValue({
    grid: [[1024,1024,8],[2,4,8],[4,2,4]], effects: {}, chain: 0, deleteAvailable: false,
  });
  vi.spyOn(Math, "random").mockReturnValue(0);
  const { result } = renderHook(useGameState);
  act(() => result.current.move("left"));
  expect(result.current.shouldShowWinModal).toBe(true);
  act(() => result.current.continueGame());
  expect(result.current.shouldShowGameOverModal).toBe(true);
  expect(result.current.stats).toMatchObject({wins: 1, games: 1, bestTile: 2048});
});

it("keeps ten undo states and resets the board on difficulty change", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const { result } = renderHook(useGameState);
  for (let i = 0; i < 12; i++) {
    const directions: logic.Direction[] = ["right", "down", "left", "up"];
    const legal = directions.find(dir => logic.moveGrid(result.current.grid, dir).moved);
    if (!legal) throw new Error("Expected a legal move");
    act(() => result.current.move(legal));
  }
  expect(result.current.moves).toBe(12);
  expect(result.current.history).toHaveLength(10);
  act(() => result.current.setDifficulty("hard"));
  expect(result.current.grid.length).toBe(3);
  expect(result.current.history).toHaveLength(0);
  expect(result.current.stats.games).toBe(1);
});

it("pauses play in statistics and persists recent games across reloads", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const view = render(<App />);
  fireEvent.keyDown(window, {key: "ArrowLeft"});
  expect(view.container.querySelectorAll('[role=group] [aria-hidden="true"]')).toHaveLength(2);
  fireEvent.click(screen.getByText("Statistics"));
  fireEvent.keyDown(window, {key: "d"});
  expect(screen.getByText("Moves: 1")).toBeTruthy();
  view.unmount();
  render(<App />);
  fireEvent.click(screen.getByText("Statistics"));
  expect(screen.getByRole("cell", {name: "4×4"})).toBeTruthy();
  expect(screen.getByRole("cell", {name: "4"})).toBeTruthy();
});

it("ignores taps, cancelled gestures and pinch gestures, then plays one move per swipe", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  render(<App />);
  const board = screen.getByRole("group", { name: /Game board/ });
  const start = { clientX: 150, clientY: 100 };
  const end = { clientX: 40, clientY: 108 };
  const release = (point: typeof start) =>
    fireEvent.touchEnd(board, { touches: [], changedTouches: [point] });
  fireEvent.touchStart(board, { touches: [start] });
  release({ clientX: 140, clientY: 100 });
  fireEvent.touchStart(board, { touches: [start] });
  fireEvent.touchCancel(board);
  release(end);
  fireEvent.touchStart(board, { touches: [start, end] });
  release(end);
  expect(screen.getByText("Moves: 0")).toBeTruthy();
  fireEvent.touchStart(board, { touches: [start] });
  release(end);
  expect(screen.getByText("Moves: 1")).toBeTruthy();
  fireEvent.touchStart(board, { touches: [start] });
  release({ clientX: 160, clientY: 200 });
  expect(screen.getByText("Moves: 2")).toBeTruthy();
});

it("shows a hint outside the board and clears it on the next move", async () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  request.mockResolvedValue("left");
  const view = render(<App />);
  fireEvent.click(screen.getByText("Hint"));
  await screen.findByText("Move left");
  expect(view.container.querySelector('[data-hint="left"]')).toBeTruthy();
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  expect(view.container.querySelector("[data-hint]")).toBeNull();
});

it("ignores a delayed hint for a previous board", async () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  let resolve!: (move: logic.Direction) => void;
  request.mockImplementation(() => new Promise(done => { resolve = done; }));
  render(<App />);
  fireEvent.click(screen.getByText("Hint"));
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  await act(async () => resolve("left"));
  expect(screen.queryByText("Move left")).toBeNull();
  expect(screen.queryByText("Finding a move…")).toBeNull();
});

it("cycles autoplay at 500, 250 and 50 ms and cancels on pause", async () => {
  vi.useFakeTimers();
  try {
    vi.spyOn(Math, "random").mockReturnValue(0);
    request.mockImplementation(async grid =>
      (["left", "right", "down", "up"] as logic.Direction[]).find(d => logic.moveGrid(grid, d).moved) ?? null);
    render(<App />);
    const button = screen.getByRole("button", { name: "Autoplay (1×)" });
    for (const [index, delay] of [500, 250, 50].entries()) {
      fireEvent.click(button);
      expect(button.textContent).toBe(["2×", "10×", "Pause"][index]);
      await act(() => vi.advanceTimersByTimeAsync(delay - 1));
      expect(screen.getByText("Moves: " + index)).toBeTruthy();
      await act(() => vi.advanceTimersByTimeAsync(1));
      expect(screen.getByText("Moves: " + (index + 1))).toBeTruthy();
      expect(screen.getByText("WITH AI")).toBeTruthy();
    }
    fireEvent.click(button);
    expect(request.mock.calls.at(-1)?.[1]?.aborted).toBe(true);
    await act(() => vi.advanceTimersByTimeAsync(1000));
    expect(screen.getByText("Moves: 3")).toBeTruthy();
    expect(button.textContent).toBe("Autoplay (1×)");
  } finally {
    vi.useRealTimers();
  }
});

function toggleMod(name: string) {
  fireEvent.click(screen.getByText("Settings"));
  fireEvent.click(screen.getByLabelText(name));
  fireEvent.click(screen.getByText("✕"));
}

it("keeps AI disabled across reloads until the last mod is off", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const view = render(<App />);
  toggleMod("Bomb");
  toggleMod("Combo");
  view.unmount();
  render(<App />);
  const hint = screen.getByText("Hint");
  const autoplay = screen.getByText("Autoplay (1×)");
  expect(hint).toHaveProperty("disabled", true);
  expect(autoplay).toHaveProperty("disabled", true);
  toggleMod("Bomb");
  expect(hint).toHaveProperty("disabled", true);
  expect(autoplay).toHaveProperty("disabled", true);
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  expect(screen.getByText("Moves: 1")).toBeTruthy();
  toggleMod("Combo");
  expect(hint).toHaveProperty("disabled", false);
  expect(autoplay).toHaveProperty("disabled", false);
});

it("stops autoplay and discards a hint that arrives after mods turn off", async () => {
  let resolve!: (move: logic.Direction) => void;
  const pending = new Promise<logic.Direction>(done => { resolve = done; });
  request.mockReturnValue(pending);
  render(<App />);
  fireEvent.click(screen.getByText("Hint"));
  fireEvent.click(screen.getByText("Autoplay (1×)"));
  toggleMod("Bomb");
  expect(screen.getByRole("status").textContent).toMatch(/mods/i);
  toggleMod("Bomb");
  await act(async () => resolve("left"));
  expect(screen.queryByText("Move left")).toBeNull();
  expect(screen.getByText("Hint")).toHaveProperty("disabled", false);
  expect(screen.getByText("Autoplay (1×)")).toBeTruthy();
  expect(request).toHaveBeenCalledTimes(2);
});

it("keeps assisted and modded records separate across undo and restart", async () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  request.mockResolvedValue("left");
  render(<App />);
  fireEvent.click(screen.getByText("Hint"));
  await screen.findByText("Move left");
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  fireEvent.click(screen.getByText("Undo"));
  expect(screen.getByText("Hint")).toHaveProperty("disabled", true);
  expect(screen.getByText("Autoplay (1×)")).toHaveProperty("disabled", true);
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  toggleMod("Combo");
  expect(screen.getByText("Moves: 0")).toBeTruthy();
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  fireEvent.click(screen.getByText("Statistics"));
  expect(screen.getByText("ALL MANUAL 0")).toBeTruthy();
  expect(screen.getByText("AI/HINT 4")).toBeTruthy();
  expect(screen.getByText("MODS 4")).toBeTruthy();
});

it("restores a deleted tile and charge without spending a move", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const {result} = renderHook(useGameState);
  act(() => result.current.toggleMod("delete"));
  const before = result.current.grid;
  act(() => result.current.removeTile(0));
  expect(result.current.grid[0][0]).toBe(0);
  expect(result.current).toMatchObject({moves: 0, score: 0, deleteAvailable: false});
  act(() => result.current.undo());
  expect(result.current).toMatchObject({grid: before, deleteAvailable: true});
});

it("restores special tiles and scoring state on undo and clears both on restart", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  localStorage.setItem("mods", JSON.stringify({ chain: true, quantum: true }));
  const {result} = renderHook(useGameState);
  const initial = result.current.effects;
  expect(initial).toEqual({0: "quantum", 1: "quantum"});
  act(() => result.current.move("left"));
  expect(result.current.score).toBe(8);
  act(() => result.current.undo());
  expect(result.current).toMatchObject({effects: initial, score: 0, moves: 0});
  act(() => result.current.toggleMod("quantum"));
  act(() => result.current.move("left"));
  act(() => result.current.move("right"));
  act(() => result.current.move("left"));
  act(() => result.current.move("left"));
  expect(result.current).toMatchObject({multiplier: 1, score: 8});
  act(() => result.current.move("left"));
  expect(result.current).toMatchObject({multiplier: 2, score: 24});
  act(() => result.current.undo());
  expect(result.current).toMatchObject({multiplier: 1, score: 8});
  act(() => result.current.restart());
  expect(result.current).toMatchObject({effects: {}, score: 0, moves: 0, multiplier: 1});
});

it("keeps a win after deleting the winning tile and reaching 2048 again", () => {
  localStorage.setItem("mods", JSON.stringify({ delete: true }));
  vi.spyOn(logic, "initGrid").mockReturnValue([[1024,1024,0],[1024,0,0],[1024,0,0]]);
  vi.spyOn(Math, "random").mockReturnValue(0);
  const { result } = renderHook(useGameState);
  act(() => result.current.move("left"));
  act(() => result.current.continueGame());
  act(() => result.current.removeTile(0));
  expect(result.current.hasWon).toBe(true);
  act(() => result.current.move("up"));
  expect(result.current.stats.wins).toBe(1);
  expect(result.current.stats.recent[0].won).toBe(true);
});

it("pauses at 512 on Hard and counts one win after continuing", () => {
  const {result} = renderHook(useGameState);
  vi.spyOn(mods, "startBoard").mockReturnValue({
    grid: [[256,256,0],[2,0,0],[0,0,0]], effects: {}, chain: 0, deleteAvailable: false,
  });
  act(() => result.current.setDifficulty("hard"));
  act(() => result.current.move("left", true));
  expect(result.current.shouldShowWinModal).toBe(true);
  expect(result.current.stats.wins).toBe(1);
  act(() => result.current.continueGame());
  act(() => result.current.move("right", true));
  expect(result.current.shouldShowWinModal).toBe(false);
  expect(result.current.moves).toBe(2);
  expect(result.current.stats.wins).toBe(1);
});

it("pauses autoplay at 2048 and resumes at the same speed after Keep Playing", async () => {
  vi.useFakeTimers();
  try {
    vi.spyOn(mods, "startBoard").mockReturnValue({
      grid: [[1024,1024,0,0],[2,0,0,0],[0,0,0,0],[0,0,0,0]], effects: {}, chain: 0, deleteAvailable: false,
    });
    request.mockImplementation(async grid => grid[0][0] === 1024 ? "left" : "right");
    render(<App />);
    fireEvent.click(screen.getByText("Autoplay (1×)"));
    fireEvent.click(screen.getByText("2×"));
    await act(() => vi.advanceTimersByTimeAsync(250));
    expect(screen.getByText("Keep Playing")).toBeTruthy();
    await act(() => vi.advanceTimersByTimeAsync(1000));
    expect(screen.getByText("Moves: 1")).toBeTruthy();
    fireEvent.click(screen.getByText("Keep Playing"));
    await act(() => vi.advanceTimersByTimeAsync(250));
    expect(screen.getByText("Moves: 2")).toBeTruthy();
    expect(screen.getByText("Hint")).toHaveProperty("disabled", false);
  } finally {
    vi.useRealTimers();
  }
});

it("only a successful undo switches subsequent scores to MODS until restart", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const {result} = renderHook(useGameState);
  act(() => result.current.undo());
  expect(result.current.category).toBe("ALL MANUAL");
  act(() => result.current.move("left", true));
  act(() => result.current.undo());
  act(() => result.current.move("left"));
  expect(result.current.category).toBe("MODS");
  expect(result.current.records).toEqual({"ALL MANUAL": 0, "AI/HINT": 4, MODS: 4});
  act(() => result.current.restart());
  expect(result.current.category).toBe("ALL MANUAL");
});

it("labels the active Best record after hints, undo, restart and mod changes", async () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  request.mockResolvedValue("left");
  render(<App />);
  const best = screen.getByText("Best").parentElement!;
  expect(best.textContent).toContain("OG");
  fireEvent.click(screen.getByText("Hint"));
  await screen.findByText("WITH AI");
  expect(best.textContent).toContain("WITH AI");
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  fireEvent.click(screen.getByText("Undo"));
  expect(best.textContent).toContain("WITH MODS");
  fireEvent.click(screen.getByText("New Game"));
  expect(best.textContent).toContain("OG");
  toggleMod("Combo");
  expect(best.textContent).toContain("WITH MODS");
});

it("keeps nine independent records across map changes and reloads without assigning legacy scores", () => {
  const legacy = JSON.stringify({"ALL MANUAL": 100, "AI/HINT": 200, MODS: 300});
  localStorage.setItem("records", legacy);
  vi.spyOn(Math, "random").mockReturnValue(0);
  const {result, unmount} = renderHook(useGameState);
  const maps = ["easy", "medium", "hard"] as const;
  for (const map of maps) {
    act(() => result.current.setDifficulty(map));
    expect(result.current.records).toEqual({"ALL MANUAL": 0, "AI/HINT": 0, MODS: 0});
    act(() => result.current.move("left"));
    expect(result.current.highScore).toBe(4);
    act(() => result.current.restart());
    act(() => result.current.move("left", true));
    expect(result.current.highScore).toBe(4);
    act(() => result.current.undo());
    expect(result.current.highScore).toBe(0);
    act(() => result.current.move("left"));
    expect(result.current.highScore).toBe(4);
  }
  unmount();
  const reloaded = renderHook(useGameState);
  for (const map of maps) {
    act(() => reloaded.result.current.setDifficulty(map));
    expect(reloaded.result.current.records).toEqual({"ALL MANUAL": 4, "AI/HINT": 4, MODS: 4});
  }
  expect(localStorage.getItem("records")).toBe(legacy);
});

it("updates the tile preview and active mod count in Settings", () => {
  render(<App />);
  fireEvent.click(screen.getByText("Settings"));
  const skin = screen.getByRole("button", {name: "Minecraft"});
  fireEvent.click(skin);
  expect(skin.getAttribute("aria-pressed")).toBe("true");
  const tiles = screen.getByRole("list");
  expect(tiles.children).toHaveLength(11);
  expect(tiles.querySelector("img")?.getAttribute("src")).toBe("skins/minecraft/2.png");
  fireEvent.click(screen.getByRole("checkbox", {name: "Bomb"}));
  expect(screen.getByText("1 active")).toBeTruthy();
  expect(screen.getByLabelText("Difficulty")).toHaveProperty("value", "medium");
});
