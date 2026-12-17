import { useEffect, useRef, useState } from "react";
import type { Grid, Direction } from "../game/logic";
import { convert } from "../utils/helpers";
import { getBestMoveFromAI } from "../utils/api";

async function getAutoMove(grid: Grid, signal?: AbortSignal): Promise<Direction | null> {
  try {
    const move = await getBestMoveFromAI(grid, signal);
    return move ? convert(move) : null;
  } catch {
    return null;
  }
}

export function useAI(grid: Grid, disabled: boolean) {
  const [result, setResult] = useState<{
    board: Grid; direction: Direction | null; loading: boolean;
  } | null>(null);
  const request = useRef(0);

  useEffect(() => () => { request.current++; }, [grid, disabled]);

  useEffect(() => {
    if (!result || result.loading) return;
    const timer = window.setTimeout(() => setResult(null), 4000);
    return () => window.clearTimeout(timer);
  }, [result]);

  const getHint = async () => {
    const id = ++request.current;
    setResult({ board: grid, direction: null, loading: true });
    const direction = await getAutoMove(grid);
    if (id === request.current) setResult({ board: grid, direction, loading: false });
  };

  if (result && (disabled || result.board !== grid)) setResult(null);
  const current = result?.board === grid ? result : null;
  return { getHint, getAutoMove, hint: current?.direction, loading: !!current?.loading };
}
