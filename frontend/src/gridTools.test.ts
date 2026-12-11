import { describe, expect, it } from "vitest";

import {
  createGrid,
  enterLetter,
  getCell,
  selectCell,
  toggleBlock,
} from "./grid";

import {
  clearAnswers,
  mirrorPosition,
  resetGrid,
  resizeGrid,
  setCellColor,
  setRebus,
  toggleCircle,
  toggleSymmetricBlock,
} from "./gridTools";

describe("Rotational symmetry", () => {
  it("mirrors coordinates in an odd grid", () => {
    expect(
      mirrorPosition(createGrid(5, 5), { row: 1, col: 0 }),
    ).toEqual({ row: 3, col: 4 });
  });

  it("mirrors coordinates in a rectangular grid", () => {
    expect(
      mirrorPosition(createGrid(4, 6), { row: 0, col: 1 }),
    ).toEqual({ row: 3, col: 4 });
  });

  it("creates both mirrored blocks", () => {
    const grid = toggleSymmetricBlock(createGrid(5, 5));

    expect(getCell(grid, { row: 0, col: 0 })?.blocked)
      .toBe(true);

    expect(getCell(grid, { row: 4, col: 4 })?.blocked)
      .toBe(true);
  });

  it("removes both mirrored blocks", () => {
    const grid = createGrid(5, 5);

    expect(
      toggleSymmetricBlock(toggleSymmetricBlock(grid)),
    ).toEqual(grid);
  });

  it("toggles the central square only once", () => {
    const grid = toggleSymmetricBlock(
      createGrid(5, 5),
      { row: 2, col: 2 },
    );

    expect(grid.cells.flat().filter((c) => c.blocked))
      .toHaveLength(1);
  });

  it("can disable symmetry", () => {
    const grid = toggleSymmetricBlock(
      createGrid(5, 5),
      { row: 0, col: 0 },
      false,
    );

    expect(grid.cells.flat().filter((c) => c.blocked))
      .toHaveLength(1);
  });

  it("handles previously asymmetric grids", () => {
    let grid = toggleBlock(
      createGrid(5, 5),
      { row: 4, col: 4 },
    );

    grid = toggleSymmetricBlock(
      grid,
      { row: 0, col: 0 },
    );

    expect(getCell(grid, { row: 4, col: 4 })?.blocked)
      .toBe(true);
  });

  it("preserves the selected location", () => {
    const grid = toggleSymmetricBlock(
      createGrid(5, 5),
      { row: 1, col: 1 },
    );

    expect(grid.selected).toEqual({ row: 1, col: 1 });
  });

  it("ignores invalid positions", () => {
    const grid = createGrid(3, 3);

    expect(
      toggleSymmetricBlock(grid, { row: -1, col: 0 }),
    ).toBe(grid);
  });
});

describe("Cell highlighting", () => {
  it("normalizes hexadecimal colors", () => {
    const grid = setCellColor(createGrid(), "#abcdef");

    expect(getCell(grid, grid.selected)?.color)
      .toBe("#ABCDEF");
  });

  it("removes custom colors", () => {
    const original = createGrid();

    expect(
      setCellColor(
        setCellColor(original, "#FFC0CB"),
        null,
      ),
    ).toEqual(original);
  });

  it.each(["pink", "#123", "#GGGGGG", "123456", ""])(
    "rejects invalid color %j",
    (color) => {
      expect(() => setCellColor(createGrid(), color))
        .toThrow();
    },
  );

  it("does not decorate blocked squares", () => {
    const grid = toggleBlock(createGrid());

    expect(setCellColor(grid, "#FFC0CB")).toBe(grid);
  });

  it("does not modify unchanged colors", () => {
    const grid = setCellColor(createGrid(), "#FFC0CB");

    expect(setCellColor(grid, "#ffc0cb")).toBe(grid);
  });
});

describe("Circles", () => {
  it("adds and removes circles", () => {
    const grid = createGrid();
    const circled = toggleCircle(grid);

    expect(getCell(circled, grid.selected)?.circled)
      .toBe(true);

    expect(toggleCircle(circled)).toEqual(grid);
  });

  it("ignores blocked squares", () => {
    const grid = toggleBlock(createGrid());

    expect(toggleCircle(grid)).toBe(grid);
  });

  it("preserves cell colors", () => {
    const grid = toggleCircle(
      setCellColor(createGrid(), "#FFC0CB"),
    );

    expect(getCell(grid, grid.selected)?.color)
      .toBe("#FFC0CB");
  });
});

describe("Rebuses", () => {
  it("stores multiple uppercase letters in one square", () => {
    const grid = setRebus(createGrid(), "cdg");

    expect(getCell(grid, grid.selected)?.answer)
      .toBe("CDG");

    expect(grid.selected).toEqual({ row: 0, col: 0 });
  });

  it("clears a rebus using empty input", () => {
    const original = createGrid();

    expect(setRebus(setRebus(original, "ABC"), ""))
      .toEqual(original);
  });

  it.each(["A1", "A B", "é", "A-B", "!"])(
    "rejects invalid rebus %j",
    (answer) => {
      expect(() => setRebus(createGrid(), answer))
        .toThrow();
    },
  );

  it("ignores blocked squares", () => {
    const grid = toggleBlock(createGrid());

    expect(setRebus(grid, "ABC")).toBe(grid);
  });

  it("preserves formatting", () => {
    const grid = setRebus(
      toggleCircle(setCellColor(createGrid(), "#FFC0CB")),
      "ABC",
    );

    expect(getCell(grid, grid.selected)).toEqual({
      answer: "ABC",
      blocked: false,
      color: "#FFC0CB",
      circled: true,
    });
  });
});

describe("Grid resizing", () => {
  it("expands a rectangular grid", () => {
    const grid = resizeGrid(createGrid(2, 3), 5, 7);

    expect(grid.rows).toBe(5);
    expect(grid.cols).toBe(7);
    expect(grid.cells.flat()).toHaveLength(35);
  });

  it("preserves existing cell content", () => {
    const original = toggleCircle(
      setCellColor(
        setRebus(createGrid(3, 3), "CAT"),
        "#FFC0CB",
      ),
    );

    const resized = resizeGrid(original, 5, 5);

    expect(getCell(resized, { row: 0, col: 0 }))
      .toEqual(getCell(original, { row: 0, col: 0 }));
  });

  it("clamps selection when shrinking", () => {
    const original = selectCell(
      createGrid(5, 5),
      { row: 4, col: 4 },
    );

    const resized = resizeGrid(original, 2, 3);

    expect(resized.selected).toEqual({ row: 1, col: 2 });
  });

  it("returns the same state for unchanged dimensions", () => {
    const grid = createGrid(3, 3);
    expect(resizeGrid(grid, 3, 3)).toBe(grid);
  });

  it("rejects invalid dimensions", () => {
    expect(() => resizeGrid(createGrid(), 0, 3))
      .toThrow();
  });

  it("does not mutate the original grid", () => {
    const grid = createGrid(3, 3);

    resizeGrid(grid, 1, 1);

    expect(grid.rows).toBe(3);
    expect(grid.cells.flat()).toHaveLength(9);
  });
});

describe("Clearing and resetting", () => {
  it("clears answers but preserves blocks and formatting", () => {
    let grid = setRebus(createGrid(3, 3), "CAT");
    grid = setCellColor(grid, "#FFC0CB");
    grid = toggleCircle(grid);
    grid = toggleBlock(grid, { row: 2, col: 2 });

    const cleared = clearAnswers(grid);

    expect(getCell(cleared, { row: 0, col: 0 }))
      .toEqual({
        answer: "",
        blocked: false,
        color: "#FFC0CB",
        circled: true,
      });

    expect(getCell(cleared, { row: 2, col: 2 })?.blocked)
      .toBe(true);
  });

  it("does not change an empty grid", () => {
    const grid = createGrid();
    expect(clearAnswers(grid)).toBe(grid);
  });

  it("does not mutate the original answer", () => {
    const grid = enterLetter(createGrid(1, 1), "A");

    clearAnswers(grid);

    expect(getCell(grid, grid.selected)?.answer).toBe("A");
  });

  it("resets all content while retaining dimensions", () => {
    const grid = toggleSymmetricBlock(
      setRebus(createGrid(3, 5), "ABC"),
    );

    expect(resetGrid(grid)).toEqual(createGrid(3, 5));
  });
});
