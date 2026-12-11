import { useEffect, useState } from "react";
import { getHealth } from "./api";

type Connection =
  | { status: "connecting" }
  | { status: "connected"; version: string }
  | { status: "offline"; message: string };

export default function App() {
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
          <h2>Welcome to Crossword Studio</h2>
          <p>
            Construct, edit, and publish your own crossword puzzles.
          </p>

          <div className="preview-grid" aria-hidden="true">
            {Array.from({ length: 225 }, (_, index) => (
              <div
                key={index}
                className="preview-cell"
              />
            ))}
          </div>

          <p className="muted">
            Interactive grid editing is not yet enabled.
          </p>
        </main>

        <aside className="clues">
          <h2>Across</h2>
          <p className="muted">No puzzle selected.</p>

          <h2>Down</h2>
          <p className="muted">No puzzle selected.</p>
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
