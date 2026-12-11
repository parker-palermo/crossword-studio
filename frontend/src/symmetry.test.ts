import { describe, expect, it } from "vitest";

import {
  createGrid,
  getCell,
  toggleBlock,
  selectCell,
} from "./grid";

import {
  countSymmetryConflicts,
  enforceRotationalSymmetry,
  hasRotationalSymmetry,
  setCellColor,
  setRebus,
  toggleCircle,
} from "./gridTools";

import {
  applyEdit,
  createHistory,
  undo,
  redo,
} from "./history";

describe("Retroactive rotational symmetry", () => {
  it("recognizes a symmetric empty grid", () => {
    expect(hasRotationalSymmetry(createGrid())).toBe(true);
  });

  it("recognizes asymmetric block placement", () => {
    const grid = toggleBlock(createGrid(5, 5));

    expect(hasRotationalSymmetry(grid)).toBe(false);
  });

  it("adds missing mirrored blocks", () => {
    const grid = toggleBlock(createGrid(5, 5));
    const result = enforceRotationalSymmetry(grid);

    expect(getCell(result, { row: 0, col: 0 })?.blocked)
      .toBe(true);

    expect(getCell(result, { row: 4, col: 4 })?.blocked)
      .toBe(true);

    expect(hasRotationalSymmetry(result)).toBe(true);
  });

  it("handles multiple asymmetric blocks", () => {
    let grid = createGrid(5, 5);

    grid = toggleBlock(grid, { row: 0, col: 1 });
    grid = toggleBlock(grid, { row: 1, col: 0 });
    grid = toggleBlock(grid, { row: 1, col: 2 });

    const result = enforceRotationalSymmetry(grid);

    expect(result.cells.flat().filter((c) => c.blocked))
      .toHaveLength(6);

    expect(hasRotationalSymmetry(result)).toBe(true);
  });

  it("handles rectangular grids", () => {
    const grid = toggleBlock(
      createGrid(4, 6),
      { row: 0, col: 2 },
    );

    const result = enforceRotationalSymmetry(grid);

    expect(getCell(result, { row: 3, col: 3 })?.blocked)
      .toBe(true);
  });

  it("leaves the center square unchanged", () => {
    const grid = toggleBlock(
      createGrid(5, 5),
      { row: 2, col: 2 },
    );

    expect(enforceRotationalSymmetry(grid)).toBe(grid);
  });

  it("does not change symmetric grids", () => {
    const grid = createGrid();

    expect(enforceRotationalSymmetry(grid)).toBe(grid);
  });

  it("is idempotent", () => {
    const result = enforceRotationalSymmetry(
      toggleBlock(createGrid()),
    );

    expect(enforceRotationalSymmetry(result)).toBe(result);
  });

  it("preserves selection and editing direction", () => {
    const grid = toggleBlock(
      createGrid(),
      { row: 1, col: 3 },
    );

    const result = enforceRotationalSymmetry(grid);

    expect(result.selected).toEqual(grid.selected);
    expect(result.direction).toBe(grid.direction);
  });

  it("does not mutate the original grid", () => {
    const grid = toggleBlock(createGrid(5, 5));

    enforceRotationalSymmetry(grid);

    expect(getCell(grid, { row: 4, col: 4 })?.blocked)
      .toBe(false);
  });

  it("does not count empty mirrored squares as conflicts", () => {
    const grid = toggleBlock(createGrid(5, 5));

    expect(countSymmetryConflicts(grid)).toBe(0);
  });

  it("counts mirrored squares containing answers", () => {
    let grid = toggleBlock(createGrid(5, 5));

    grid = selectCell(grid, { row: 4, col: 4 });
    grid = setRebus(grid, "CAT");

    expect(countSymmetryConflicts(grid)).toBe(1);
  });

  it("counts squares containing decorations", () => {
    let grid = toggleBlock(createGrid(5, 5));

    grid = selectCell(grid, { row: 4, col: 4 });
    grid = setCellColor(grid, "#FFC0CB");
    grid = toggleCircle(grid);

    expect(countSymmetryConflicts(grid)).toBe(1);
  });

  it("clears content when converting a square to a block", () => {
    let grid = toggleBlock(createGrid(5, 5));

    grid = selectCell(grid, { row: 4, col: 4 });
    grid = setRebus(grid, "CAT");
    grid = setCellColor(grid, "#FFC0CB");
    grid = toggleCircle(grid);

    const result = enforceRotationalSymmetry(grid);

    expect(getCell(result, { row: 4, col: 4 }))
      .toEqual({
        answer: "",
        blocked: true,
        color: null,
        circled: false,
      });
  });

  it("preserves unrelated answers and decorations", () => {
    let grid = toggleBlock(createGrid(5, 5));

    grid = selectCell(grid, { row: 1, col: 1 });
    grid = setRebus(grid, "ABC");
    grid = setCellColor(grid, "#AED6F1");

    const result = enforceRotationalSymmetry(grid);

    expect(getCell(result, { row: 1, col: 1 }))
      .toEqual(getCell(grid, { row: 1, col: 1 }));
  });

  it("can undo the entire symmetry transformation", () => {
    const grid = toggleBlock(createGrid(5, 5));
    const symmetric = enforceRotationalSymmetry(grid);

    const history = applyEdit(
      createHistory(grid),
      symmetric,
    );

    expect(history.past).toHaveLength(1);
    expect(undo(history).present).toBe(grid);
    expect(redo(undo(history)).present).toBe(symmetric);
  });
});
