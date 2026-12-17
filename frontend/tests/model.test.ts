import { expect, it } from "vitest";
import { loadModel } from "../src/ai/policy";

function model() {
  const data = new ArrayBuffer(168 + 4 * 16 ** 5 * 2);
  new Uint8Array(data).set(new TextEncoder().encode("NT4x5h1\0"));
  return data;
}

it("decodes signed and subnormal half weights with float32 accumulation", () => {
  const data = model();
  const grid = Array.from({length: 4}, () => [0,0,0,0]);
  const weights = new Uint16Array(data, 168);
  weights[0] = 0x3e00;
  weights[16 ** 5] = 0xbc00;
  weights[2 * 16 ** 5] = 0x0200;
  expect(loadModel(data)(grid)).toBe(4 + 8 * 2 ** -15);
});

it("rejects malformed and non-finite weights", () => {
  const data = model();
  expect(() => loadModel(data.slice(0, 168))).toThrow();
  new Uint16Array(data,168)[0] = 0x7c00;
  expect(() => loadModel(data)).toThrow();
});
