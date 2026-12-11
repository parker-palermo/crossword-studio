import { useEffect, useState } from "react";
import { getHealth } from "./api";
import CrosswordGrid from "./CrosswordGrid";
import { createGrid, extractEntries } from "./grid";
import type { GridState } from "./grid";
import GridToolbar from "./GridToolbar";
import {
  applyEdit,
  createHistory,
  undo,
  redo,
} from "./history";

type Connection =
  | { status: "connecting" }
  | { status: "connected"; version: string }
  | { status: "offline"; message: string };

export default function App() {
  const [history, setHistory] = useState(
    () => createHistory(createGrid()),
  );

  const [symmetry, setSymmetry] = useState(false);
  const grid = history.present;

  function setGrid(
    next: GridState | ((previous: GridState) => GridState),
  ) {
    setHistory((previous) =>
      applyEdit(
        previous,
        typeof next === "function"
          ? next(previous.present)
          : next,
      ),
    );
  }

  function undoEdit() {
    setHistory(undo);
  }

  function redoEdit() {
    setHistory(redo);
  }
  const entries = extractEntries(grid);

  const [connection, setConnection] =
    useState<Connection>({ status: "connecting" });

  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    getHealth(controller.signal)
      .then((health) => {
        if (!controller.signal.aborted) {
          setConnection({
            status: "connected",
            version: health.version,
          });
        }
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setConnection({
            status: "offline",
            message:
              error instanceof Error
                ? error.message
                : "Unknown connection error",
          });
        }
      });

    return () => controller.abort();
  }, [attempt]);

  function reconnect() {
    setConnection({ status: "connecting" });
    setAttempt((previous) => previous + 1);
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Crossword Studio</h1>
        <span className="subtitle">Construction workspace</span>
      </header>

      <div className="workspace">
        <aside className="sidebar">
          <h2>My puzzles</h2>
          <p className="muted">Puzzle library coming next.</p>
        </aside>

        <main className="editor">
          <h2>Untitled crossword</h2>

          <p className="muted">
            {grid.rows} × {grid.cols} · Construction mode
          </p>

          <GridToolbar
            key={`${grid.rows},${grid.cols}`}
            grid={grid}
            onChange={setGrid}
            symmetry={symmetry}
            onSymmetryChange={setSymmetry}
            canUndo={history.past.length > 0}
            canRedo={history.future.length > 0}
            onUndo={undoEdit}
            onRedo={redoEdit}
          />

          <CrosswordGrid
            grid={grid}
            onChange={setGrid}
            symmetry={symmetry}
            onUndo={undoEdit}
            onRedo={redoEdit}
          />

          <div className="editor-details">
            <span>
              Row {grid.selected.row + 1},
              column {grid.selected.col + 1}
            </span>

            <span>
              Direction: {grid.direction}
            </span>
          </div>

          <p className="muted keyboard-help">
            Type letters to fill squares. Use arrows to navigate,
            Space to switch direction, and period or right-click
            to toggle black squares.
          </p>
        </main>

        <aside className="clues">
          {(["across", "down"] as const).map((direction) => (
            <section key={direction}>
              <h2>
                {direction === "across" ? "Across" : "Down"}
              </h2>

              <div className="entry-list">
                {entries
                  .filter((entry) => entry.direction === direction)
                  .map((entry) => (
                    <button
                      key={`${entry.number}-${entry.direction}`}
                      className="entry-item"
                      onClick={() =>
                        setGrid((previous) => ({
                          ...previous,
                          selected: entry.start,
                          direction: entry.direction,
                        }))
                      }
                    >
                      <strong>{entry.number}</strong>
                      <span>{entry.pattern}</span>
                    </button>
                  ))}
              </div>
            </section>
          ))}
        </aside>
      </div>

      <footer className="statusbar" aria-live="polite">
        <span className={`status ${connection.status}`}>
          {connection.status === "connecting" &&
            "Connecting to backend..."}

          {connection.status === "connected" &&
            `Backend connected - v${connection.version}`}

          {connection.status === "offline" &&
            `Backend unavailable: ${connection.message}`}
        </span>

        <button
          onClick={reconnect}
          disabled={connection.status === "connecting"}
        >
          Reconnect
        </button>
      </footer>
    </div>
  );
}
