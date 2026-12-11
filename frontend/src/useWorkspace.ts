import {
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { createGrid } from "./grid";
import type { GridState } from "./grid";

import {
  applyEdit,
  createHistory,
  redo,
  undo,
} from "./history";

import {
  fingerprint,
  toDocument,
  toGrid,
} from "./puzzle";

import type {
  Clue,
  PuzzleSummary,
  ValidationReport,
} from "./puzzle";

import {
  listPuzzles,
  openPuzzle,
  savePuzzle,
  validatePuzzle,
} from "./puzzleApi";

const DEFAULT_TITLE = "Untitled crossword";

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "Unexpected error";
}

export function useWorkspace(
  connected: boolean,
  checkSymmetry = false,
) {
  const [history, setHistory] = useState(
    () => createHistory(createGrid()),
  );

  const [title, setTitle] = useState(DEFAULT_TITLE);
  const [author, setAuthor] = useState("");
  const [clues, setClues] = useState<Clue[]>([]);
  const [id, setId] = useState<string | null>(null);

  const [library, setLibrary] =
    useState<PuzzleSummary[]>([]);

  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);

  const [error, setError] = useState("");
  const [libraryError, setLibraryError] = useState("");

  const [report, setReport] =
    useState<ValidationReport | null>(null);

  const [validationError, setValidationError] =
    useState("");

  const [validating, setValidating] = useState(false);

  const [libraryVersion, setLibraryVersion] =
    useState(0);

  const [baseline, setBaseline] = useState(
    () => fingerprint(
      toDocument(createGrid(), DEFAULT_TITLE, ""),
    ),
  );

  const grid = history.present;

  const document = useMemo(
    () => toDocument(grid, title, author, clues),
    [grid.cells, grid.rows, grid.cols, title, author, clues],
  );

  const currentFingerprint = useMemo(
    () => fingerprint(document),
    [document],
  );

  const dirty = currentFingerprint !== baseline;

  useEffect(() => {
    if (!dirty && !busy) {
      return;
    }

    function beforeUnload(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = "";
    }

    window.addEventListener(
      "beforeunload",
      beforeUnload,
    );

    return () =>
      window.removeEventListener(
        "beforeunload",
        beforeUnload,
      );
  }, [dirty, busy]);

  useEffect(() => {
    if (!connected) {
      return;
    }

    const controller = new AbortController();

    setLibraryError("");

    listPuzzles(controller.signal)
      .then((items) => {
        if (!controller.signal.aborted) {
          setLibrary(items);
        }
      })
      .catch((failure: unknown) => {
        if (!controller.signal.aborted) {
          setLibraryError(errorMessage(failure));
        }
      });

    return () => controller.abort();
  }, [connected, libraryVersion]);

  useEffect(() => {
    setReport(null);
    setValidationError("");

    if (!connected) {
      setValidating(false);
      return;
    }

    const controller = new AbortController();

    setValidating(true);

    const timer = window.setTimeout(() => {
      validatePuzzle(
        document,
        controller.signal,
        checkSymmetry,
      )
        .then((result) => {
          if (!controller.signal.aborted) {
            setReport(result);
          }
        })
        .catch((failure: unknown) => {
          if (!controller.signal.aborted) {
            setValidationError(errorMessage(failure));
          }
        })
        .finally(() => {
          if (!controller.signal.aborted) {
            setValidating(false);
          }
        });
    }, 400);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [document, connected, checkSymmetry]);

  function setGrid(
    next: GridState | ((previous: GridState) => GridState),
  ) {
    if (busyRef.current) {
      return;
    }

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
    if (!busyRef.current) {
      setHistory(undo);
    }
  }

  function redoEdit() {
    if (!busyRef.current) {
      setHistory(redo);
    }
  }

  function allowDiscard(): boolean {
    return (
      !dirty ||
      window.confirm("Discard unsaved changes?")
    );
  }

  function newPuzzle() {
    if (busyRef.current || !allowDiscard()) {
      return;
    }

    const blank = createGrid();

    setHistory(createHistory(blank));
    setTitle(DEFAULT_TITLE);
    setAuthor("");
    setClues([]);
    setId(null);
    setError("");

    setBaseline(
      fingerprint(
        toDocument(blank, DEFAULT_TITLE, ""),
      ),
    );
  }

  async function save() {
    if (!connected || busyRef.current) {
      return;
    }

    busyRef.current = true;
    setBusy(true);
    setError("");

    try {
      const saved = await savePuzzle(document, id);

      setId(saved.summary.id);
      setBaseline(fingerprint(saved.puzzle));

      setLibraryVersion((previous) => previous + 1);
    } catch (failure: unknown) {
      setError(errorMessage(failure));
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  async function open(puzzleId: string) {
    if (
      !connected ||
      busyRef.current ||
      !allowDiscard()
    ) {
      return;
    }

    busyRef.current = true;
    setBusy(true);
    setError("");

    try {
      const saved = await openPuzzle(puzzleId);

      setHistory(
        createHistory(toGrid(saved.puzzle)),
      );

      setTitle(saved.puzzle.title);
      setAuthor(saved.puzzle.author);
      setClues(saved.puzzle.clues);
      setId(saved.summary.id);

      setBaseline(fingerprint(saved.puzzle));
    } catch (failure: unknown) {
      setError(errorMessage(failure));
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  return {
    grid,
    history,
    setGrid,
    undoEdit,
    redoEdit,
    title,
    setTitle,
    author,
    setAuthor,
    id,
    dirty,
    busy,
    error,
    library,
    libraryError,
    report,
    validating,
    validationError,
    newPuzzle,
    save,
    open,
    refreshLibrary: () =>
      setLibraryVersion((previous) => previous + 1),
  };
}
