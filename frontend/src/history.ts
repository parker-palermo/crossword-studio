import type { GridState } from "./grid";

export const HISTORY_LIMIT = 100;

export interface GridHistory {
  past: GridState[];
  present: GridState;
  future: GridState[];
}

export function createHistory(grid: GridState): GridHistory {
  return {
    past: [],
    present: grid,
    future: [],
  };
}

export function applyEdit(
  history: GridHistory,
  next: GridState,
): GridHistory {
  if (next === history.present) {
    return history;
  }

  if (
    next.cells === history.present.cells &&
    next.rows === history.present.rows &&
    next.cols === history.present.cols
  ) {
    return {
      ...history,
      present: next,
    };
  }

  return {
    past: [...history.past, history.present].slice(
      -HISTORY_LIMIT,
    ),
    present: next,
    future: [],
  };
}

export function undo(history: GridHistory): GridHistory {
  const previous = history.past.at(-1);

  if (!previous) {
    return history;
  }

  return {
    past: history.past.slice(0, -1),
    present: previous,
    future: [history.present, ...history.future],
  };
}

export function redo(history: GridHistory): GridHistory {
  const next = history.future[0];

  if (!next) {
    return history;
  }

  return {
    past: [...history.past, history.present].slice(
      -HISTORY_LIMIT,
    ),
    present: next,
    future: history.future.slice(1),
  };
}
