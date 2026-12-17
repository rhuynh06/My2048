// Current score + high score display
import styles from "../styles/ScoreBoard.module.css";

const recordLabels = {
  "ALL MANUAL": "OG",
  "AI/HINT": "WITH AI",
  MODS: "WITH MODS",
};

interface ScoreBoardProps {
  score: number;
  highScore: number;
  category: keyof typeof recordLabels;
}

const ScoreBoard: React.FC<ScoreBoardProps> = ({ score, highScore, category }) => {
  return (
      <div className={styles.scoreboard}>
        <div className={styles.scoreItem}>
          <div className={styles.label}>Score</div>
          <div className={styles.value}>{score}</div>
        </div>
        <div className={styles.scoreItem}>
          <div className={styles.label}>Best</div>
          <div className={styles.value}>{highScore}</div>
          <div className={styles.category}>{recordLabels[category]}</div>
        </div>
      </div>

  );
};

export default ScoreBoard;
