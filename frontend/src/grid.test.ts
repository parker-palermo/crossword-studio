import { describe, expect, it } from "vitest";

import {
  backspace,
  cellNumbers,
  clearCell,
  createGrid,
  enterLetter,
  extractEntries,
  getCell,
  getRun,
  isOpen,
  moveCursor,
  selectCell,
  switchDirection,
  toggleBlock,
} from "./grid";

describe("Grid creation", () => {
  it("creates a default 15 by 15 grid", () => {
    const grid = createGrid();
    expect(grid.rows).toBe(15);
    expect(grid.cols).toBe(15);
    expect(grid.cells.flat()).toHaveLength(225);
  });

  it("creates independent cell objects", () => {
    const grid = createGrid(2, 2);
    expect(getCell(grid, { row: 0, col: 0 }))
      .not.toBe(getCell(grid, { row: 0, col: 1 }));
  });

  it.each([
    [0, 3],
    [3, 0],
    [-1, 3],
    [1.5, 3],
    [1000, 1000],
    [Infinity, 1],
  ])("rejects dimensions %s by %s", (rows, cols) => {
    expect(() => createGrid(rows, cols)).toThrow();
  });

  it("handles out of bounds coordinates", () => {
    const grid = createGrid(3, 3);
    expect(getCell(grid, { row: -1, col: 0 }))
      .toBeUndefined();
    expect(isOpen(grid, { row: 3, col: 0 }))
      .toBe(false);
  });
});

describe("Cell selection", () => {
  it("selects a different cell", () => {
    const grid = createGrid(3, 3);
    const selected = selectCell(grid, { row: 2, col: 1 });

    expect(selected.selected).toEqual({ row: 2, col: 1 });
    expect(selected.direction).toBe("across");
  });

  it("switches direction on repeated selection", () => {
    const grid = createGrid(3, 3);
    expect(selectCell(grid, grid.selected).direction)
      .toBe("down");
  });

  it("ignores invalid selection", () => {
    const grid = createGrid(3, 3);
    expect(selectCell(grid, { row: 4, col: 4 })).toBe(grid);
  });

  it("switches direction in both directions", () => {
    const grid = createGrid();
    expect(switchDirection(switchDirection(grid)).direction)
      .toBe("across");
  });
});

describe("Letter entry", () => {
  it("uppercases letters and advances", () => {
    const grid = enterLetter(createGrid(3, 3), "a");

    expect(getCell(grid, { row: 0, col: 0 })?.answer)
      .toBe("A");
    expect(grid.selected).toEqual({ row: 0, col: 1 });
  });

  it("advances downward in down mode", () => {
    const grid = enterLetter(
      switchDirection(createGrid(3, 3)),
      "b",
    );

    expect(grid.selected).toEqual({ row: 1, col: 0 });
  });

  it("does not mutate the original grid", () => {
    const original = createGrid(3, 3);
    const updated = enterLetter(original, "C");

    expect(getCell(original, original.selected)?.answer)
      .toBe("");
    expect(updated.cells).not.toBe(original.cells);
    expect(updated.cells[1]).toBe(original.cells[1]);
  });

  it.each(["1", "!", "", "AB", "é"])(
    "ignores invalid input %j",
    (input) => {
      const grid = createGrid();
      expect(enterLetter(grid, input)).toBe(grid);
    },
  );

  it("does not type into blocked cells", () => {
    const grid = toggleBlock(createGrid());
    expect(enterLetter(grid, "A")).toBe(grid);
  });

  it("skips black squares while advancing", () => {
    let grid = createGrid(1, 4);
    grid = toggleBlock(grid, { row: 0, col: 1 });
    grid = selectCell(grid, { row: 0, col: 0 });
    grid = enterLetter(grid, "A");

    expect(grid.selected).toEqual({ row: 0, col: 2 });
  });

  it("stays within grid boundaries", () => {
    const grid = enterLetter(createGrid(1, 1), "A");
    expect(grid.selected).toEqual({ row: 0, col: 0 });
  });
});

describe("Block editing", () => {
  it("creates and removes black squares", () => {
    const original = createGrid();
    const blocked = toggleBlock(original);
    const restored = toggleBlock(blocked);

    expect(getCell(blocked, blocked.selected)?.blocked)
      .toBe(true);
    expect(restored).toEqual(original);
  });

  it("discards the answer when blocking a cell", () => {
    let grid = enterLetter(createGrid(1, 1), "A");
    grid = toggleBlock(grid);
    grid = toggleBlock(grid);

    expect(getCell(grid, grid.selected)?.answer).toBe("");
  });

  it("ignores out of bounds block placement", () => {
    const grid = createGrid(2, 2);
    expect(toggleBlock(grid, { row: 2, col: 2 })).toBe(grid);
  });
});

describe("Navigation and deletion", () => {
  it("allows arrows to select black squares", () => {
    let grid = toggleBlock(
      createGrid(2, 3),
      { row: 0, col: 1 },
    );

    grid = selectCell(grid, { row: 0, col: 0 });
    grid = moveCursor(grid, "across", 1);

    expect(getCell(grid, grid.selected)?.blocked).toBe(true);
  });

  it("does not navigate outside the grid", () => {
    const grid = moveCursor(createGrid(), "across", -1);
    expect(grid.selected).toEqual({ row: 0, col: 0 });
  });

  it("clears the current answer without moving", () => {
    const grid = enterLetter(createGrid(1, 1), "A");
    const cleared = clearCell(grid);

    expect(getCell(cleared, cleared.selected)?.answer)
      .toBe("");
    expect(cleared.selected).toEqual(grid.selected);
  });

  it("backspace clears an occupied current square", () => {
    const grid = enterLetter(createGrid(1, 1), "A");
    expect(backspace(grid)).toEqual(createGrid(1, 1));
  });

  it("backspace moves backward from an empty square", () => {
    const grid = enterLetter(createGrid(1, 3), "A");
    const cleared = backspace(grid);

    expect(cleared.selected).toEqual({ row: 0, col: 0 });
    expect(getCell(cleared, cleared.selected)?.answer)
      .toBe("");
  });

  it("preserves blocked squares during deletion", () => {
    const grid = toggleBlock(createGrid());
    expect(clearCell(grid)).toBe(grid);
    expect(backspace(grid)).toBe(grid);
  });
});

describe("Entry extraction", () => {
  it("numbers a 3 by 3 grid in row-major order", () => {
    const entries = extractEntries(createGrid(3, 3));

    expect(
      entries.map(({ number, direction }) => [
        number,
        direction,
      ]),
    ).toEqual([
      [1, "across"],
      [1, "down"],
      [2, "down"],
      [3, "down"],
      [4, "across"],
      [5, "across"],
    ]);
  });

  it("shares numbers at crossing entry starts", () => {
    const numbers = cellNumbers(
      extractEntries(createGrid(3, 3)),
    );

    expect(numbers.size).toBe(5);
    expect(numbers.get("0,0")).toBe(1);
    expect(numbers.get("2,0")).toBe(5);
  });

  it("excludes one-cell entries", () => {
    expect(extractEntries(createGrid(1, 1))).toEqual([]);
  });

  it("excludes fully blocked grids", () => {
    const grid = toggleBlock(createGrid(1, 1));
    expect(extractEntries(grid)).toEqual([]);
  });

  it("includes current answers in entry patterns", () => {
    let grid = createGrid(1, 3);
    grid = enterLetter(grid, "C");
    grid = enterLetter(grid, "A");

    expect(extractEntries(grid)[0]?.pattern).toBe("CA.");
  });

  it("recalculates entries when blocks are placed", () => {
    const grid = toggleBlock(
      createGrid(1, 5),
      { row: 0, col: 2 },
    );

    expect(
      extractEntries(grid).map((entry) => entry.pattern),
    ).toEqual(["..", ".."]);
  });

  it("finds the full run from an interior cell", () => {
    expect(
      getRun(
        createGrid(1, 3),
        { row: 0, col: 1 },
        "across",
      ),
    ).toEqual([
      { row: 0, col: 0 },
      { row: 0, col: 1 },
      { row: 0, col: 2 },
    ]);
  });

  it("returns no run for a blocked cell", () => {
    const grid = toggleBlock(createGrid());
    expect(getRun(grid, grid.selected, "across"))
      .toEqual([]);
  });
});
