import { describe, expect, it } from "vitest";

import {
  createGrid,
  enterLetter,
  getCell,
  selectCell,
  switchDirection,
  toggleBlock,
} from "./grid";

import {
  resizeGrid,
  setCellColor,
  toggleSymmetricBlock,
} from "./gridTools";

import {
  applyEdit,
  createHistory,
  HISTORY_LIMIT,
  redo,
  undo,
} from "./history";

describe("Editing history", () => {
  it("initializes with no undo or redo entries", () => {
    const grid = createGrid();
    const history = createHistory(grid);

    expect(history.present).toBe(grid);
    expect(history.past).toEqual([]);
    expect(history.future).toEqual([]);
  });

  it("records changes to cell content", () => {
    const grid = createGrid();
    const updated = enterLetter(grid, "A");

    const history = applyEdit(createHistory(grid), updated);

    expect(history.past).toEqual([grid]);
    expect(history.present).toBe(updated);
  });

  it("ignores identical states", () => {
    const grid = createGrid();
    const history = createHistory(grid);

    expect(applyEdit(history, grid)).toBe(history);
  });

  it("does not record cell selection changes", () => {
    const grid = createGrid();

    const history = applyEdit(
      createHistory(grid),
      selectCell(grid, { row: 1, col: 1 }),
    );

    expect(history.past).toEqual([]);
    expect(history.present.selected)
      .toEqual({ row: 1, col: 1 });
  });

  it("does not record direction changes", () => {
    const grid = createGrid();

    const history = applyEdit(
      createHistory(grid),
      switchDirection(grid),
    );

    expect(history.past).toEqual([]);
    expect(history.present.direction).toBe("down");
  });

  it("undoes letter entry", () => {
    const original = createGrid();

    const history = applyEdit(
      createHistory(original),
      enterLetter(original, "A"),
    );

    expect(undo(history).present).toBe(original);
  });

  it("redoes an undone edit", () => {
    const grid = createGrid();
    const updated = enterLetter(grid, "A");

    const history = applyEdit(createHistory(grid), updated);

    expect(redo(undo(history)).present).toBe(updated);
  });

  it("supports several consecutive undo operations", () => {
    let history = createHistory(createGrid(1, 3));

    for (const letter of "CAT") {
      history = applyEdit(
        history,
        enterLetter(history.present, letter),
      );
    }

    history = undo(undo(history));

    expect(getCell(history.present, { row: 0, col: 0 })?.answer)
      .toBe("C");

    expect(getCell(history.present, { row: 0, col: 1 })?.answer)
      .toBe("");

    expect(history.future).toHaveLength(2);
  });

  it("discards redo history after a new edit", () => {
    const grid = createGrid();

    let history = applyEdit(
      createHistory(grid),
      enterLetter(grid, "A"),
    );

    history = undo(history);

    history = applyEdit(
      history,
      enterLetter(history.present, "B"),
    );

    expect(history.future).toEqual([]);
    expect(redo(history)).toBe(history);
  });

  it("preserves redo history after selection changes", () => {
    const grid = createGrid();

    let history = undo(
      applyEdit(createHistory(grid), enterLetter(grid, "A")),
    );

    history = applyEdit(
      history,
      selectCell(history.present, { row: 1, col: 1 }),
    );

    expect(history.future).toHaveLength(1);
  });

  it("handles unavailable undo", () => {
    const history = createHistory(createGrid());
    expect(undo(history)).toBe(history);
  });

  it("handles unavailable redo", () => {
    const history = createHistory(createGrid());
    expect(redo(history)).toBe(history);
  });

  it("limits history size", () => {
    let history = createHistory(createGrid(1, 1));

    for (let i = 0; i < HISTORY_LIMIT + 10; i++) {
      history = applyEdit(
        history,
        toggleBlock(history.present),
      );
    }

    expect(history.past).toHaveLength(HISTORY_LIMIT);
  });

  it("undoes symmetric block placement as one operation", () => {
    const original = createGrid(5, 5);

    const history = applyEdit(
      createHistory(original),
      toggleSymmetricBlock(original),
    );

    expect(history.past).toHaveLength(1);
    expect(undo(history).present).toBe(original);
  });

  it("undoes color changes", () => {
    const grid = createGrid();

    const history = applyEdit(
      createHistory(grid),
      setCellColor(grid, "#FFC0CB"),
    );

    expect(undo(history).present).toBe(grid);
  });

  it("restores cells removed by resizing", () => {
    let grid = createGrid(5, 5);

    grid = toggleBlock(grid, { row: 4, col: 4 });

    const history = applyEdit(
      createHistory(grid),
      resizeGrid(grid, 3, 3),
    );

    const restored = undo(history).present;

    expect(restored.rows).toBe(5);
    expect(restored.cols).toBe(5);
    expect(getCell(restored, { row: 4, col: 4 })?.blocked)
      .toBe(true);
  });

  it("preserves original history objects", () => {
    const grid = createGrid();
    const history = createHistory(grid);

    applyEdit(history, enterLetter(grid, "A"));

    expect(history.past).toEqual([]);
    expect(history.present).toBe(grid);
  });
});
