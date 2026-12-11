import {
  backspace,
  clearCell,
  enterLetter,
  moveCursor,
  switchDirection,
  toggleBlock,
} from "./grid";

import type { GridState } from "./grid";

export function isEditorKey(key: string): boolean {
  return (
    /^[A-Za-z]$/.test(key) ||
    [
      "ArrowUp",
      "ArrowDown",
      "ArrowLeft",
      "ArrowRight",
      "Backspace",
      "Delete",
      " ",
      ".",
      "#",
    ].includes(key)
  );
}

export function handleGridKey(
  grid: GridState,
  key: string,
): GridState {
  switch (key) {
    case "ArrowUp":
      return moveCursor(grid, "down", -1);

    case "ArrowDown":
      return moveCursor(grid, "down", 1);

    case "ArrowLeft":
      return moveCursor(grid, "across", -1);

    case "ArrowRight":
      return moveCursor(grid, "across", 1);

    case "Backspace":
      return backspace(grid);

    case "Delete":
      return clearCell(grid);

    case " ":
      return switchDirection(grid);

    case ".":
    case "#":
      return toggleBlock(grid);

    default:
      return enterLetter(grid, key);
  }
}
