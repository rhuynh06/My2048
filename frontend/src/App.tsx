import { useState, useEffect } from "react";
import { useGameState } from "./hooks/useGameState";
import { useKeyboard } from "./hooks/useKeyboard";
import { useAI } from "./hooks/useAI";
import { useLocalStorage } from "./hooks/useLocalStorage";
import type { Direction } from "./game/logic";

import StatisticsPanel from "./components/StatisticsPanel";
import GameBoard from "./components/GameBoard";
import GameControls from "./components/GameControls";
import ScoreBoard from "./components/ScoreBoard";
import Modal from "./components/Modal";
import SettingsPanel from "./components/SettingsPanel";
import HintButton from "./components/HintButton";
import AutoplayToggle from "./components/AutoPlayToggle";
import UpdateList from "./components/UpdatesList";

import header from "/header.png";
import "./App.css";
import styles from "./styles/App.module.css";
import { ChartColumn, Settings2, Newspaper } from "lucide-react";

function App() {
  const {
    grid,
    score,
    highScore, stats, slides, history,
    mods, toggleMod, effects, multiplier, records, category, usedUndo, setAssisted,
    deleting, setDeleting, deleteAvailable, removeTile,
    moves,
    gameOver, goal,
    difficulty,
    move,
    restart,
    undo,
    setDifficulty,
    continueGame,
    shouldShowWinModal,
    shouldShowGameOverModal,
  } = useGameState();

  const [skinMode, setSkinMode] = useLocalStorage("skinMode", "numbers");
  const aiDisabled = category === "MODS";
  const { getHint, hint, loading, getAutoMove } = useAI(grid, aiDisabled);
  const [showSettings, setShowSettings] = useState(false);
  const [autoplay, setAutoplay] = useState<0 | 1 | 2 | 10>(0);
  const [showStats, setShowStats] = useState(false);
  const [showUpdates, setShowUpdates] = useState(false);
  const paused = showUpdates || showStats || showSettings || shouldShowWinModal || gameOver;

  // Player move
  const play = (dir: Direction) => {
    if (!paused && !deleting) move(dir);
  };
  useKeyboard(play);

  if (hint && category === "ALL MANUAL") setAssisted(true);

  // Autoplay
  const toggleAutoplay = () => {
    setAutoplay(speed => speed === 0 ? 1 : speed === 1 ? 2 : speed === 2 ? 10 : 0);
  };

  useEffect(() => {
    if (aiDisabled || !autoplay || paused) return;
    const controller = new AbortController();
    const { signal } = controller;
    // Request the next move during the delay, then wait for both to finish.
    const decision = getAutoMove(grid, signal);
    const timer = window.setTimeout(async () => {
      const direction = await decision;
      if (signal.aborted) return;
      if (direction) move(direction, true);
      else setAutoplay(0);
    }, 500 / autoplay);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [aiDisabled, autoplay, grid, paused, getAutoMove, move]);

  // Preload Skins
  useEffect(() => {
    const values = [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048];
    values.forEach((v) => {
      const img = new Image();
      img.src = `skins/${skinMode}/${v}.png`;
    });
  }, [skinMode]);

  return (
    <div className={styles.layout}>
      <header className={styles.header}>
        <h1><img src={header} alt="My2048" /></h1>
        <ScoreBoard score={score} highScore={highScore} category={category} />
      </header>
      <nav className={styles.topControls} aria-label="Game menu">
        <button onClick={() => setShowSettings(true)}><Settings2 />Settings</button>
        <button onClick={() => setShowStats(true)}><ChartColumn />Statistics</button>
        <button onClick={() => setShowUpdates(true)}><Newspaper />Updates</button>
      </nav>

      <Modal show={showUpdates} onClose={() => setShowUpdates(false)} title="Updates">
        <UpdateList />
      </Modal>
      <Modal show={showStats} onClose={() => setShowStats(false)} title="Statistics">
        <h3>Best scores</h3>
        <div className={styles.status}>
          {Object.entries(records).map(([name, value]) => (
            <span key={name} className={name === category ? styles.cue : undefined}>{name} {value}</span>
          ))}
        </div>
        <StatisticsPanel stats={stats} />
      </Modal>

      {/* SETTINGS MODAL */}
      <Modal wide show={showSettings} onClose={() => setShowSettings(false)} title="Settings">
        <SettingsPanel
          difficulty={difficulty}
          onDifficultyChange={(mode) => {
            setDifficulty(mode);
            setShowSettings(false);
          }}
          skinMode={skinMode}
          onSkinChange={setSkinMode}
          mods={mods}
          onModToggle={name => {
            setAutoplay(0);
            toggleMod(name);
          }}
        />
      </Modal>

       {/* WIN MODAL */}
      <Modal
        show={shouldShowWinModal}
        onClose={() => continueGame()}
        title="You Win!"
      >
        <p>Congratulations, you reached {goal}!</p>
        <div style={{ display: "flex", justifyContent: "space-around", marginTop: 20 }}>
          <button onClick={restart}>New Game</button>
          <button onClick={continueGame}>Keep Playing</button>
        </div>
      </Modal>

       {/* LOSE MODAL */}
      <Modal
        show={shouldShowGameOverModal}
        onClose={restart}
        title="Game Over"
      >
        <p>No more moves available.</p>
        <div style={{ marginTop: 20 }}>
          <button onClick={restart}>Try again</button>
        </div>
      </Modal>

      <div className={styles.status}>
        <span>Moves: {moves}</span>
        {!!autoplay && <span className={styles.speed}>{autoplay}×</span>}
        <span role="status" className={hint ? styles.cue : undefined}>
          {usedUndo && !Object.values(mods).some(Boolean) ? "Undo counts as MODS. Start a new game to use AI." :
          aiDisabled ? "Turn off mods to use hints and autoplay." : loading ? "Finding a move…" : hint ? (
            <><b aria-hidden="true">{{ up: "↑", down: "↓", left: "←", right: "→" }[hint]}</b> Move {hint}</>
          ) : hint === null ? "Hint unavailable" : (
            <>{grid.length} × {grid.length} · {difficulty}</>
          )}
        </span>
      </div>
      <div className={styles.playArea} data-hint={hint || undefined} data-fast={autoplay === 10}>
        <GameBoard effects={effects} onDelete={deleting ? removeTile : undefined} onSwipe={play} slides={slides} moves={moves} grid={grid} skinMode={skinMode} />
      </div>

      {(mods.delete || mods.chain || mods.combo) && (
        <div className={styles.status}>
          {(mods.chain || mods.combo) && <span>Multiplier {multiplier}×</span>}
          {mods.delete && (
            <button disabled={!deleteAvailable} aria-pressed={deleting} onClick={() => setDeleting(!deleting)}>
              {deleting ? "Tap a tile or cancel" : deleteAvailable ? "Delete (1)" : "Delete used"}
            </button>
          )}
        </div>
      )}
      <div className={styles.actions}>
        <GameControls
          onRestart={restart}
          onUndo={() => {
            setAutoplay(0);
            undo();
          }}
          undoDisabled={gameOver || !history.length}
        />

        <HintButton
          onHint={getHint}
          disabled={aiDisabled || loading}
        />

        <AutoplayToggle
          disabled={aiDisabled}
          autoplay={autoplay}
          onToggle={toggleAutoplay}
        />
      </div>
    </div>
  );
}

export default App;