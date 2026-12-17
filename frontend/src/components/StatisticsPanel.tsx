import type { Statistics } from "../hooks/useGameState";
import styles from "../styles/Statistics.module.css";

export default function StatisticsPanel({ stats }: { stats: Statistics }) {
  const rate = stats.games ? (100 * stats.wins / stats.games).toFixed(1) + "%" : "—";
  return (
    <div className={styles.panel}>
      <dl>
        <div><dt>Games played</dt><dd>{stats.games}</dd></div>
        <div><dt>Wins</dt><dd>{stats.wins}</dd></div>
        <div><dt>Win rate</dt><dd>{rate}</dd></div>
        <div><dt>Highest tile</dt><dd>{stats.bestTile || "—"}</dd></div>
      </dl>
      <p>Games count from the first move, including autoplay and restarts. A win means reaching 512 on Hard or 2048 on Medium and Easy.</p>
      {stats.recent.length > 0 && (
        <table>
          <caption>Recent games · newest first</caption>
          <thead><tr><th>Board</th><th>Moves</th><th>Score</th><th>Won</th></tr></thead>
          <tbody>{stats.recent.map(({ size, moves, score, won }, i) => (
            <tr key={i}><td>{size}×{size}</td><td>{moves}</td><td>{score}</td><td>{won ? "Yes" : "—"}</td></tr>
          ))}</tbody>
        </table>
      )}
    </div>
  );
}
