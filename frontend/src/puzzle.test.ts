import { describe, expect, it } from "vitest";

import {
  createGrid,
  enterLetter,
  selectCell,
  switchDirection,
} from "./grid";

import {
  setCellColor,
  setRebus,
  toggleCircle,
} from "./gridTools";

import {
  fingerprint,
  parsePuzzle,
  parseSavedPuzzle,
  parseSummary,
  parseValidation,
  toDocument,
  toGrid,
} from "./puzzle";

function example() {
  return toDocument(
    createGrid(3, 4),
    "Example crossword",
    "Author",
  );
}

describe("Puzzle document", () => {
  it("includes the portable schema version", () => {
    expect(example().version).toBe(1);
  });

  it("preserves dimensions and metadata", () => {
    const puzzle = example();

    expect(puzzle.rows).toBe(3);
    expect(puzzle.cols).toBe(4);
    expect(puzzle.title).toBe("Example crossword");
    expect(puzzle.author).toBe("Author");
  });

  it("does not serialize selection or direction", () => {
    expect(example()).not.toHaveProperty("selected");
    expect(example()).not.toHaveProperty("direction");
  });

  it("preserves decorations and rebuses", () => {
    const grid = toggleCircle(
      setCellColor(
        setRebus(createGrid(3, 3), "CDG"),
        "#FFC0CB",
      ),
    );

    const restored = toGrid(
      parsePuzzle(
        toDocument(grid, "Example", ""),
      ),
    );

    expect(restored.cells).toEqual(grid.cells);
  });

  it("preserves existing clues", () => {
    const puzzle = {
      ...example(),
      clues: [{
        row: 0,
        col: 0,
        direction: "across",
        clue: "Example clue",
      }],
    };

    expect(parsePuzzle(puzzle)).toEqual(puzzle);
  });

  it("preserves orphaned clues", () => {
    const puzzle = {
      ...example(),
      clues: [{
        row: 20,
        col: 20,
        direction: "down",
        clue: "Orphaned",
      }],
    };

    expect(parsePuzzle(puzzle)).toEqual(puzzle);
  });

  it("round-trips valid puzzle documents", () => {
    expect(
      parsePuzzle(JSON.parse(JSON.stringify(example()))),
    ).toEqual(example());
  });
});

describe("Puzzle validation", () => {
  it.each([null, [], {}, "puzzle"])(
    "rejects invalid documents %j",
    (value) => {
      expect(() => parsePuzzle(value)).toThrow();
    },
  );

  it.each([
    { version: 2 },
    { rows: 0 },
    { rows: 1.5 },
    { cols: -1 },
    { rows: 1000, cols: 1000 },
    { title: 123 },
    { cells: [] },
    { clues: null },
  ])("rejects malformed fields %j", (fields) => {
    expect(
      () => parsePuzzle({ ...example(), ...fields }),
    ).toThrow();
  });

  it("rejects invalid cell answers", () => {
    const puzzle = example();
    const cell = puzzle.cells[0]?.[0];

    if (!cell) {
      throw new Error("Missing test cell");
    }

    cell.answer = "123";

    expect(() => parsePuzzle(puzzle)).toThrow();
  });

  it("rejects decorated blocked cells", () => {
    const puzzle = example();
    const cell = puzzle.cells[0]?.[0];

    if (!cell) {
      throw new Error("Missing test cell");
    }

    cell.blocked = true;
    cell.circled = true;

    expect(() => parsePuzzle(puzzle)).toThrow();
  });

  it("rejects duplicate clue keys", () => {
    const clue = {
      row: 0,
      col: 0,
      direction: "across",
      clue: "Example",
    };

    expect(
      () => parsePuzzle({
        ...example(),
        clues: [clue, clue],
      }),
    ).toThrow();
  });
});

describe("Dirty-state fingerprints", () => {
  it("detects letter changes", () => {
    const grid = createGrid();

    expect(
      fingerprint(toDocument(grid, "Title", "")),
    ).not.toBe(
      fingerprint(
        toDocument(
          enterLetter(grid, "A"),
          "Title",
          "",
        ),
      ),
    );
  });

  it("ignores selection changes", () => {
    const grid = createGrid();

    expect(
      fingerprint(toDocument(grid, "Title", "")),
    ).toBe(
      fingerprint(
        toDocument(
          selectCell(grid, { row: 2, col: 2 }),
          "Title",
          "",
        ),
      ),
    );
  });

  it("ignores direction changes", () => {
    const grid = createGrid();

    expect(
      fingerprint(toDocument(grid, "Title", "")),
    ).toBe(
      fingerprint(
        toDocument(switchDirection(grid), "Title", ""),
      ),
    );
  });

  it("detects title changes", () => {
    expect(fingerprint(example())).not.toBe(
      fingerprint({ ...example(), title: "New" }),
    );
  });

  it("detects author changes", () => {
    expect(fingerprint(example())).not.toBe(
      fingerprint({ ...example(), author: "New" }),
    );
  });

  it("detects decoration changes", () => {
    const grid = createGrid();

    expect(
      fingerprint(toDocument(grid, "Title", "")),
    ).not.toBe(
      fingerprint(
        toDocument(toggleCircle(grid), "Title", ""),
      ),
    );
  });

  it("normalizes clue ordering", () => {
    const puzzle = parsePuzzle({
      ...example(),
      clues: [
        {
          row: 1,
          col: 0,
          direction: "across",
          clue: "First",
        },
        {
          row: 0,
          col: 1,
          direction: "down",
          clue: "Second",
        },
      ],
    });

    expect(fingerprint(puzzle)).toBe(
      fingerprint({
        ...puzzle,
        clues: [...puzzle.clues].reverse(),
      }),
    );
  });
});

describe("API response parsing", () => {
  const summary = {
    id: "example-id",
    title: "Example crossword",
    author: "Author",
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  };

  it("parses valid puzzle summaries", () => {
    expect(parseSummary(summary)).toEqual(summary);
  });

  it("rejects invalid puzzle summaries", () => {
    expect(() => parseSummary({})).toThrow();
  });

  it("parses saved puzzles", () => {
    const saved = { summary, puzzle: example() };
    expect(parseSavedPuzzle(saved)).toEqual(saved);
  });

  it("rejects invalid saved puzzles", () => {
    expect(() => parseSavedPuzzle(null)).toThrow();
  });

  it("parses validation reports", () => {
    const report = {
      valid: true,
      ready: false,
      error_count: 0,
      warning_count: 1,
      issues: [{
        code: "missing_clue",
        severity: "warning",
        message: "Missing clue",
      }],
    };

    expect(parseValidation(report)).toEqual(report);
  });

  it("rejects malformed validation reports", () => {
    expect(() => parseValidation({})).toThrow();
  });

  it("rejects invalid severity values", () => {
    expect(
      () => parseValidation({
        valid: true,
        ready: false,
        error_count: 0,
        warning_count: 1,
        issues: [{
          code: "example",
          severity: "unknown",
          message: "Example",
        }],
      }),
    ).toThrow();
  });
});
