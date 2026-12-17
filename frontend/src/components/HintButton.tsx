import { Lightbulb } from "lucide-react";
// Button that triggers AI hint
import styles from "../styles/Button.module.css";

interface HintButtonProps {
  onHint: () => void;
  disabled: boolean;
}

const HintButton: React.FC<HintButtonProps> = ({ onHint, disabled }) => {
  return (
    <button
      className={`${styles.buttonBase} ${styles.hint}`}
      onClick={onHint}
      disabled={disabled}
    >
      <Lightbulb />Hint
    </button>
  );
};

export default HintButton;
