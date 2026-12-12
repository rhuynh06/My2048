import { Play, Pause, FastForward } from "lucide-react";
import styles from "../styles/Button.module.css";

interface AutoplayToggleProps {
  autoplay: 0 | 1 | 2 | 10;
  onToggle: () => void;
}

export default function AutoplayToggle({ autoplay, onToggle }: AutoplayToggleProps) {
  return (
    <button
      className={`${styles.buttonBase} ${styles.autoplay}`}
      onClick={onToggle}
      aria-pressed={!!autoplay}
    >
      {!autoplay ? <><Play />Autoplay (1×)</> :
        autoplay === 10 ? <><Pause />Pause</> :
          <><FastForward />{autoplay === 1 ? "2×" : "10×"}</>}
    </button>
  );
}
