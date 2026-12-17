import type { Grid, Direction } from "../game/logic";

let worker: Worker | undefined;
let sequence = 0;
const pending = new Map<number, (move: Direction | null) => void>();
const models = new URL(import.meta.env.BASE_URL + "models/", location.href);

export async function getBestMoveFromAI(grid: Grid, signal?: AbortSignal): Promise<Direction | null> {
  if (signal?.aborted) return null;
  if (!worker) {
    worker = new Worker(new URL("../ai/worker.ts", import.meta.url), {type: "module"});
    worker.onmessage = ({data}) => pending.get(data.id)?.(data.direction);
    worker.onerror = () => {
      worker?.terminate();
      worker = undefined;
      for (const done of pending.values()) done(null);
    };
  }
  const suffix = grid.length === 4 ? "" : `-${grid.length}`;
  const url = new URL(`ntuple${suffix}-f16-v1.bin`, models).href;
  const id = ++sequence;
  return new Promise(resolve => {
    const abort = () => done(null);
    function done(direction: Direction | null) {
      pending.delete(id);
      signal?.removeEventListener("abort", abort);
      resolve(direction);
    }
    pending.set(id, done);
    signal?.addEventListener("abort", abort);
    worker!.postMessage({grid, id, url});
  });
}
