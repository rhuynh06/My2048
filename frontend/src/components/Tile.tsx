import { Bomb, Snowflake } from "lucide-react";
import type { Effects } from "../game/mods";
import styles from "../styles/Tile.module.css";

interface TileProps {
  value: number;
  position: { row: number; col: number };
  origin?: { row: number; col: number };
  effect?: Effects[number];
  onDelete?: () => void;
  arrival?: number;
  skinMode: string;
}

const Tile: React.FC<TileProps> = ({ value, position, skinMode, origin, arrival, effect, onDelete }) => {
  const tileClass =
    value === 0 ? styles.empty : styles[`tile-${value}`] || styles["tile-default"];

  const isImageMode = skinMode !== "numbers";

  const frozen = typeof effect === "number";
  const label = frozen ? "Frozen " + value + ", thaws in " + effect + (effect === 1 ? " move" : " moves")
    : effect === "bomb" ? "Bomb " + value
    : effect === "quantum" ? "Quantum " + value + " or " + value * 2
    : String(value);

  const renderContent = () => {
    if (value === 0) return "";

    if (effect === "quantum") return <span className={styles.quantum}>{value}/{value * 2}</span>;
    if (isImageMode) {
      const src = `skins/${skinMode}/${value}.png`;
      return (
        <img
          src={src}
          alt={value.toString()}
          onError={(e) => {
            // default skin (numbers)
            (e.target as HTMLImageElement).replaceWith(value.toString());
          }}
        />
      );
    }

    return value;
  };

  const animation = origin ? styles.slide : arrival === undefined ? "" :
    arrival === 0 ? styles.spawn : arrival === 2 ? styles.merge : styles.settle;
  const offset = (delta: number) => "calc(" + delta + " * (100% + var(--gap)))";

  return (
    <div
      className={`${styles.tile} ${tileClass} ${animation}`}
      aria-hidden={!!origin}
      role={effect && !onDelete ? "img" : undefined}
      aria-label={effect && !onDelete ? label : undefined}
      style={{
        ...(origin && {
          "--x": offset(origin.col - position.col),
          "--y": offset(origin.row - position.row),
        }),
        gridRowStart: position.row + 1,
        gridColumnStart: position.col + 1,
      }}
    >
      {renderContent()}
      {effect === "bomb" && <span className={styles.bomb}><Bomb /></span>}
      {frozen && <span className={styles.frozen}><Snowflake />{effect}</span>}
      {onDelete && (
        <button className={styles.remove} onClick={onDelete}
          aria-label={`Delete ${label}, row ${position.row + 1}, column ${position.col + 1}`} />
      )}
    </div>
  );
};

export default Tile;
