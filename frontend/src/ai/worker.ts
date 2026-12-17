import { choose, loadModel, type Evaluate } from "./policy";
import type { Grid } from "../game/logic";

let model: Promise<Evaluate | undefined> | undefined;
self.onmessage = async ({data}: MessageEvent<{id:number; grid:Grid; url:string}>) => {
  const {id, grid, url} = data;
  if (grid.length === 4) {
    model ??= fetch(url).then(response => {
      if (!response.ok) throw Error("Model unavailable");
      return response.arrayBuffer();
    }).then(loadModel).catch(() => undefined);
  }
  const direction = choose(grid, grid.length === 4 ? await model : undefined);
  self.postMessage({id, direction});
};
