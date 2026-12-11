import { describe, expect, it } from "vitest";

import { createGrid, getCell } from "./grid";
import { handleGridKey, isEditorKey } from "./keyboard";

describe("Keyboard controls", () => {
  it.each([
    "A", "z", "ArrowUp", "ArrowDown", "ArrowLeft",
    "ArrowRight", "Backspace", "Delete", " ", ".", "#",
  ])("recognizes editor key %j", (key) => {
    expect(isEditorKey(key)).toBe(true);
  });

  it.each(["Tab", "Escape", "Enter", "Shift", "1", "F5"])(
    "ignores unrelated key %j",
    (key) => {
      expect(isEditorKey(key)).toBe(false);
    },
  );

  it("enters letters through keyboard commands", () => {
    const grid = handleGridKey(createGrid(3, 3), "a");

    expect(getCell(grid, { row: 0, col: 0 })?.answer)
      .toBe("A");
    expect(grid.selected.col).toBe(1);
  });

  it("moves horizontally", () => {
    let grid = handleGridKey(createGrid(), "ArrowRight");
    expect(grid.selected.col).toBe(1);

    grid = handleGridKey(grid, "ArrowLeft");
    expect(grid.selected.col).toBe(0);
  });

  it("moves vertically and changes direction", () => {
    let grid = handleGridKey(createGrid(), "ArrowDown");
    expect(grid.selected.row).toBe(1);
    expect(grid.direction).toBe("down");

    grid = handleGridKey(grid, "ArrowUp");
    expect(grid.selected.row).toBe(0);
  });

  it("toggles direction with Space", () => {
    expect(handleGridKey(createGrid(), " ").direction)
      .toBe("down");
  });

  it.each([".", "#"])("toggles a block with %j", (key) => {
    const grid = handleGridKey(createGrid(), key);
    expect(getCell(grid, grid.selected)?.blocked).toBe(true);
  });

  it("deletes letters with Backspace", () => {
    const grid = handleGridKey(createGrid(1, 1), "A");
    expect(handleGridKey(grid, "Backspace"))
      .toEqual(createGrid(1, 1));
  });

  it("deletes letters with Delete", () => {
    const grid = handleGridKey(createGrid(1, 1), "A");
    expect(handleGridKey(grid, "Delete"))
      .toEqual(createGrid(1, 1));
  });

  it("ignores unsupported keys", () => {
    const grid = createGrid();
    expect(handleGridKey(grid, "Escape")).toBe(grid);
  });
});
