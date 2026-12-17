import { useRef } from "react";
import type { Effects } from "../game/mods";
import Tile from "./Tile";
import type { Direction, Grid, Slide } from "../game/logic";
import styles from "../styles/Gameboard.module.css";

interface GameBoardProps {
  grid: Grid;
  skinMode: string;
  slides: Slide[];
  moves: number;
  effects: Effects;
  onDelete?: (id: number) => void;
  onSwipe: (direction: Direction) => void;
}

export default function GameBoard({ grid, skinMode, slides, moves, onSwipe, effects, onDelete }: GameBoardProps) {
  const start = useRef<{ x: number; y: number } | null>(null);
  const size = grid.length;
  const cells = grid.flat();
  const position = (id: number) => ({ row: Math.floor(id / size), col: id % size });
  const arrivals = new Map<number, number>();
  for (const { to } of slides) arrivals.set(to, (arrivals.get(to) ?? 0) + 1);
  const tracks = 'repeat(' + size + ', minmax(0, 1fr))';

  return (
    <div className={styles.gameBoard} role="group" aria-label="Game board. Swipe or use arrow keys to move."
      onTouchStart={({ touches }) => {
        start.current = touches.length === 1
          ? { x: touches[0].clientX, y: touches[0].clientY } : null;
      }}
      onTouchCancel={() => { start.current = null; }}
      onTouchEnd={({ changedTouches, touches }) => {
        const origin = start.current;
        start.current = null;
        if (onDelete || !origin || touches.length || changedTouches.length !== 1) return;
        const dx = changedTouches[0].clientX - origin.x;
        const dy = changedTouches[0].clientY - origin.y;
        if (Math.max(Math.abs(dx), Math.abs(dy)) < 24) return;
        if (Math.abs(dx) > Math.abs(dy)) onSwipe(dx > 0 ? "right" : "left");
        else onSwipe(dy > 0 ? "down" : "up");
      }}
      style={{ gridTemplateColumns: tracks, gridTemplateRows: tracks }}>
      {cells.map((_, id) => (
        <Tile key={id} value={0} position={position(id)} skinMode={skinMode} />
      ))}
      {slides.map(({ from, to, value }) => (
        <Tile key={moves + "-slide-" + from} value={value} skinMode={skinMode}
          position={position(to)} origin={position(from)} />
      ))}
      {cells.map((value, id) => value > 0 && (
        <Tile key={moves + "-tile-" + id} value={value} position={position(id)}
          effect={effects[id]} onDelete={onDelete && (() => onDelete(id))}
          skinMode={skinMode} arrival={slides.length ? arrivals.get(id) ?? 0 : undefined} />
      ))}
    </div>
  );
}
