import { choose, loadModel, type Evaluate } from "./policy";
import type { Grid } from "../game/logic";

const models = new Map<number, Promise<Evaluate | undefined>>();
self.onmessage = async ({data}: MessageEvent<{id:number; grid:Grid; url:string}>) => {
  const {id, grid, url} = data;
  const size = grid.length;
  let model = models.get(size);
  if (!model) {
    model = fetch(url).then(response => {
      if (!response.ok) throw Error("Model unavailable");
      return response.arrayBuffer();
    }).then(buffer => loadModel(buffer, size)).catch(() => undefined);
    models.set(size, model);
  }
  const direction = choose(grid, await model);
  self.postMessage({id, direction});
};
