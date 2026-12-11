import { createGrid } from "./grid";
import type { Cell, Direction, GridState } from "./grid";

export interface Clue {
  row: number;
  col: number;
  direction: Direction;
  clue: string;
}

export interface PuzzleDocument {
  version: 1;
  title: string;
  author: string;
  rows: number;
  cols: number;
  cells: Cell[][];
  clues: Clue[];
}

export interface PuzzleSummary {
  id: string;
  title: string;
  author: string;
  created_at: string;
  updated_at: string;
}

export interface SavedPuzzle {
  summary: PuzzleSummary;
  puzzle: PuzzleDocument;
}

export interface ValidationIssue {
  code: string;
  severity: "error" | "warning";
  message: string;
}

export interface ValidationReport {
  valid: boolean;
  ready: boolean;
  error_count: number;
  warning_count: number;
  issues: ValidationIssue[];
}

function isObject(
  value: unknown,
): value is Record<string, unknown> {
  return (
    typeof value === "object" &&
    value !== null &&
    !Array.isArray(value)
  );
}

function isCell(value: unknown): value is Cell {
  return (
    isObject(value) &&
    typeof value.answer === "string" &&
    /^[A-Z]*$/.test(value.answer) &&
    typeof value.blocked === "boolean" &&
    typeof value.circled === "boolean" &&
    (
      value.color === null ||
      (
        typeof value.color === "string" &&
        /^#[0-9A-Fa-f]{6}$/.test(value.color)
      )
    ) &&
    (
      !value.blocked ||
      (
        value.answer === "" &&
        value.color === null &&
        !value.circled
      )
    )
  );
}

function isClue(value: unknown): value is Clue {
  return (
    isObject(value) &&
    typeof value.row === "number" &&
    Number.isInteger(value.row) &&
    value.row >= 0 &&
    typeof value.col === "number" &&
    Number.isInteger(value.col) &&
    value.col >= 0 &&
    (
      value.direction === "across" ||
      value.direction === "down"
    ) &&
    typeof value.clue === "string"
  );
}

export function parsePuzzle(
  value: unknown,
): PuzzleDocument {
  if (
    !isObject(value) ||
    value.version !== 1 ||
    typeof value.title !== "string" ||
    typeof value.author !== "string" ||
    typeof value.rows !== "number" ||
    typeof value.cols !== "number" ||
    !Number.isInteger(value.rows) ||
    !Number.isInteger(value.cols) ||
    value.rows < 1 ||
    value.cols < 1 ||
    value.rows * value.cols > 100_000 ||
    !Array.isArray(value.cells) ||
    !Array.isArray(value.clues)
  ) {
    throw new Error("Invalid puzzle document");
  }

  const cols = value.cols;

  if (
    value.cells.length !== value.rows ||
    !value.cells.every(
      (row: unknown) =>
        Array.isArray(row) &&
        row.length === cols &&
        row.every(isCell),
    ) ||
    !value.clues.every(isClue)
  ) {
    throw new Error("Invalid puzzle cells or clues");
  }

  const clues: Clue[] = value.clues;

  const keys = clues.map(
    (clue) =>
      `${clue.row},${clue.col},${clue.direction}`,
  );

  if (new Set(keys).size !== keys.length) {
    throw new Error("Duplicate clue keys");
  }

  return {
    version: 1,
    title: value.title,
    author: value.author,
    rows: value.rows,
    cols: value.cols,
    cells: value.cells,
    clues,
  };
}

export function parseSummary(
  value: unknown,
): PuzzleSummary {
  if (
    !isObject(value) ||
    typeof value.id !== "string" ||
    typeof value.title !== "string" ||
    typeof value.author !== "string" ||
    typeof value.created_at !== "string" ||
    typeof value.updated_at !== "string"
  ) {
    throw new Error("Invalid puzzle summary");
  }

  return {
    id: value.id,
    title: value.title,
    author: value.author,
    created_at: value.created_at,
    updated_at: value.updated_at,
  };
}

export function parseSavedPuzzle(
  value: unknown,
): SavedPuzzle {
  if (!isObject(value)) {
    throw new Error("Invalid saved puzzle");
  }

  return {
    summary: parseSummary(value.summary),
    puzzle: parsePuzzle(value.puzzle),
  };
}

export function parseValidation(
  value: unknown,
): ValidationReport {
  if (
    !isObject(value) ||
    typeof value.valid !== "boolean" ||
    typeof value.ready !== "boolean" ||
    typeof value.error_count !== "number" ||
    typeof value.warning_count !== "number" ||
    !Number.isInteger(value.error_count) ||
    !Number.isInteger(value.warning_count) ||
    value.error_count < 0 ||
    value.warning_count < 0 ||
    !Array.isArray(value.issues)
  ) {
    throw new Error("Invalid validation report");
  }

  const issues: ValidationIssue[] = value.issues.map(
    (issue: unknown): ValidationIssue => {
      if (
        !isObject(issue) ||
        typeof issue.code !== "string" ||
        typeof issue.message !== "string" ||
        (
          issue.severity !== "error" &&
          issue.severity !== "warning"
        )
      ) {
        throw new Error("Invalid validation issue");
      }

      return {
        code: issue.code,
        severity: issue.severity,
        message: issue.message,
      };
    },
  );

  return {
    valid: value.valid,
    ready: value.ready,
    error_count: value.error_count,
    warning_count: value.warning_count,
    issues,
  };
}

export function toDocument(
  grid: GridState,
  title: string,
  author: string,
  clues: Clue[] = [],
): PuzzleDocument {
  return {
    version: 1,
    title,
    author,
    rows: grid.rows,
    cols: grid.cols,
    cells: grid.cells,
    clues,
  };
}

export function toGrid(
  puzzle: PuzzleDocument,
): GridState {
  return {
    ...createGrid(puzzle.rows, puzzle.cols),
    cells: puzzle.cells,
  };
}

export function fingerprint(
  puzzle: PuzzleDocument,
): string {
  const clues = [...puzzle.clues].sort(
    (a, b) =>
      a.row - b.row ||
      a.col - b.col ||
      a.direction.localeCompare(b.direction),
  );

  return JSON.stringify({
    version: puzzle.version,
    title: puzzle.title,
    author: puzzle.author,
    rows: puzzle.rows,
    cols: puzzle.cols,
    cells: puzzle.cells.map((row) =>
      row.map((cell) => ({
        answer: cell.answer,
        blocked: cell.blocked,
        color: cell.color,
        circled: cell.circled,
      })),
    ),
    clues: clues.map((clue) => ({
      row: clue.row,
      col: clue.col,
      direction: clue.direction,
      clue: clue.clue,
    })),
  });
}
