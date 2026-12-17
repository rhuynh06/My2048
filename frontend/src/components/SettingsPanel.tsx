import { Check, Grid3X3, Palette, SlidersHorizontal } from "lucide-react";
import type { Difficulty } from "../hooks/useGameState";
import styles from "../styles/SettingPanels.module.css";

interface SettingsPanelProps {
  difficulty: Difficulty;
  onDifficultyChange: (value: Difficulty) => void;
  skinMode: string;
  onSkinChange: (value: string) => void;
  mods: Record<string, boolean>;
  onModToggle: (name: string) => void;
}

const skins = {
  numbers: "Numbers",
  "solo-leveling": "Solo Leveling",
  slime: "Slime",
  programming: "Coding",
  minecraft: "Minecraft",
  "video-games": "Video Games",
  "board-games": "Board Games",
  pokemon: "Pokémon",
};

const modDescriptions = {
  bomb: "Merge a bomb to clear the surrounding 3×3 area.",
  combo: "Multiply points by the number of merges in one move.",
  chain: "Score on consecutive moves to build a multiplier.",
  delete: "Remove one tile per game without spending a move.",
  frozen: "Frozen tiles stay in place for three moves.",
  quantum: "Match either value. The highest shared value merges into a regular tile.",
};

const tiles = [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048];

function preview(skin: string, value: number) {
  return skin === "numbers" ? value : <img src={`skins/${skin}/${value}.png`} alt="" />;
}

export default function SettingsPanel({
  difficulty, onDifficultyChange, skinMode, onSkinChange, mods, onModToggle,
}: SettingsPanelProps) {
  const active = Object.values(mods).filter(Boolean).length;
  return (
    <div className={styles.panel}>
      <div>
        <div className={styles.difficulty}>
          <label htmlFor="difficulty"><Grid3X3 />Difficulty</label>
          <select id="difficulty" value={difficulty}
            onChange={event => onDifficultyChange(event.target.value as Difficulty)}>
            <option value="easy">Easy · 5×5</option>
            <option value="medium">Medium · 4×4</option>
            <option value="hard">Hard · 3×3</option>
          </select>
        </div>
        <p>Changing difficulty starts a new game.</p>

        <h3><Palette />Tile skin</h3>
        <div className={styles.skins}>
          {Object.entries(skins).map(([id, name]) => (
            <button key={id} type="button" aria-pressed={skinMode === id}
              onClick={() => onSkinChange(id)}>
              <span aria-hidden="true">{preview(id, 128)}</span>
              {name}
              {skinMode === id && <Check className={styles.check} />}
            </button>
          ))}
        </div>
        <h4>Tile progression</h4>
        <ol className={styles.tiles}>
          {tiles.map(value => (
            <li key={value}>
              <span>{preview(skinMode, value)}</span>
              {skinMode !== "numbers" && value}
            </li>
          ))}
        </ol>
      </div>

      <section className={styles.mods}>
        <h3><SlidersHorizontal />Mods <small>{active} active</small></h3>
        <p>Changing mods restarts the game. Active mods disable hints and autoplay.</p>
        {Object.entries(modDescriptions).map(([id, description]) => (
          <label key={id} className={styles.row}>
            <span>
              <strong id={id + "-name"}>{id[0].toUpperCase() + id.slice(1)}</strong>
              <span id={id + "-description"}>{description}</span>
            </span>
            <input type="checkbox" aria-labelledby={id + "-name"} aria-describedby={id + "-description"}
              checked={!!mods[id]} onChange={() => onModToggle(id)} />
          </label>
        ))}
        <p>Combo and Chain stack up to 10×. Each enabled special tile has a 10% chance per spawn.</p>
      </section>
    </div>
  );
}
