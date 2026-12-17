import { RotateCcw, Undo2 } from "lucide-react";
// Buttons: restart, difficulty, toggles
import styles from "../styles/Button.module.css";

interface GameControlProps {
  onRestart: () => void;
  onUndo: () => void;
  undoDisabled: boolean;
}

const GameControls: React.FC<GameControlProps> = ({
  onRestart,
  onUndo,
  undoDisabled,
}) => {
  return (
    <>
      <button 
        className={`${styles.buttonBase}
        ${styles.primary}`}
        onClick={onRestart}
      >
        <RotateCcw />New Game
      </button>
      <button
        className={`${styles.buttonBase} ${styles.primary}`}
        title="Undo counts as MODS and disables hints and autoplay until restart."
        onClick={onUndo}
        disabled={undoDisabled}
      >
        <Undo2 />Undo
      </button>
    </>
  );
};

export default GameControls;
