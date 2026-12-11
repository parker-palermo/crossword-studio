import { useEffect, useState } from "react";
import { getHealth } from "./api";
import CrosswordGrid from "./CrosswordGrid";
import { extractEntries } from "./grid";
import GridToolbar from "./GridToolbar";
import {
  countSymmetryConflicts,
  enforceRotationalSymmetry,
  hasRotationalSymmetry,
} from "./gridTools";
import { useWorkspace } from "./useWorkspace";

type Connection =
  | { status: "connecting" }
  | { status: "connected"; version: string }
  | { status: "offline"; message: string };

export default function App() {
  const [symmetry, setSymmetry] = useState(false);

  const [connection, setConnection] =
    useState<Connection>({ status: "connecting" });

  const [attempt, setAttempt] = useState(0);

  const connected = connection.status === "connected";
  const workspace = useWorkspace(connected, symmetry);

  const {
    grid,
    history,
    setGrid,
    undoEdit,
    redoEdit,
  } = workspace;

  const entries = extractEntries(grid);

  useEffect(() => {
    if (symmetry && !hasRotationalSymmetry(grid)) {
      setSymmetry(false);
    }
  }, [grid, symmetry]);

  function changeSymmetry(enabled: boolean) {
    if (workspace.busy) {
      return;
    }

    if (!enabled) {
      setSymmetry(false);
      return;
    }

    const conflicts = countSymmetryConflicts(grid);

    if (
      conflicts > 0 &&
      !window.confirm(
        `Applying symmetry will erase content or decorations ` +
        `from ${conflicts} square(s). Continue?`,
      )
    ) {
      return;
    }

    setGrid(enforceRotationalSymmetry(grid));
    setSymmetry(true);
  }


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
          <div className="library-actions">
            <button
              disabled={workspace.busy}
              onClick={workspace.newPuzzle}
            >
              New puzzle
            </button>

            <button
              disabled={!connected || workspace.busy}
              onClick={workspace.refreshLibrary}
            >
              Refresh
            </button>
          </div>

          {workspace.libraryError && (
            <p role="alert" className="tool-error">
              {workspace.libraryError}
            </p>
          )}

          {!connected && (
            <p className="muted">Library unavailable offline.</p>
          )}

          {connected && workspace.library.length === 0 && (
            <p className="muted">No saved puzzles.</p>
          )}

          <div className="library-list">
            {workspace.library.map((item) => (
              <button
                key={item.id}
                className="library-item"
                aria-current={workspace.id === item.id}
                disabled={!connected || workspace.busy}
                onClick={() => void workspace.open(item.id)}
              >
                <strong>{item.title || "Untitled crossword"}</strong>
                <span>{item.author || "Unknown author"}</span>
              </button>
            ))}
          </div>
        </aside>

        <main className="editor">
          <div className="puzzle-metadata">
            <label>
              Title
              <input
                value={workspace.title}
                disabled={workspace.busy}
                onChange={(event) =>
                  workspace.setTitle(event.target.value)
                }
              />
            </label>

            <label>
              Author
              <input
                value={workspace.author}
                disabled={workspace.busy}
                onChange={(event) =>
                  workspace.setAuthor(event.target.value)
                }
              />
            </label>

            <div className="save-controls">
              <button
                className="primary-button"
                disabled={
                  !connected ||
                  workspace.busy ||
                  (workspace.id !== null && !workspace.dirty)
                }
                onClick={() => void workspace.save()}
              >
                {workspace.busy ? "Working..." : "Save puzzle"}
              </button>

              <span className="muted" aria-live="polite">
                {workspace.busy
                  ? "Working..."
                  : workspace.dirty
                    ? "Unsaved changes"
                    : workspace.id === null
                      ? "New puzzle"
                      : "All changes saved"}
              </span>
            </div>

            {workspace.error && (
              <p className="tool-error" role="alert">
                {workspace.error}
              </p>
            )}
          </div>

          <p className="muted">
            {grid.rows} × {grid.cols} · Construction mode
          </p>

          <div
            className="editable-region"
            inert={workspace.busy}
          >
          <GridToolbar
            key={`${grid.rows},${grid.cols}`}
            grid={grid}
            onChange={setGrid}
            symmetry={symmetry}
            onSymmetryChange={changeSymmetry}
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

          </div>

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
          <section className="validation-panel">
            <h3>Puzzle validation</h3>

            <p className="muted">
              Validation issues do not prevent saving your
              crossword. You can resolve them at any time.
            </p>

            <p className="muted">
              Rotational symmetry: {symmetry
                ? "Required"
                : "Optional"}
            </p>


            {!connected && (
              <p className="muted">
                Connect to the backend to validate.
              </p>
            )}

            {workspace.validating && (
              <p className="muted">Checking crossword...</p>
            )}

            {workspace.validationError && (
              <p className="tool-error" role="alert">
                {workspace.validationError}
              </p>
            )}

            {workspace.report && (
              <>
                <div className="validation-summary">
                  <strong>
                    {workspace.report.ready
                      ? "Ready"
                      : workspace.report.valid
                        ? "Structurally valid"
                        : "Structural issues found"}
                  </strong>

                  <span>
                    {workspace.report.error_count} errors ·{" "}
                    {workspace.report.warning_count} warnings
                  </span>
                </div>

                <ul className="validation-issues">
                  {workspace.report.issues.map((issue, index) => (
                    <li
                      key={`${issue.code}-${index}`}
                      className={`issue-${issue.severity}`}
                    >
                      {issue.message}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </section>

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
