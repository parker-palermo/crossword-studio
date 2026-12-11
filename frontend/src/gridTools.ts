import {
  createGrid,
  emptyCell,
  getCell,
  replaceCell,
  samePosition,
  toggleBlock,
} from "./grid";

import type { Coordinate, GridState } from "./grid";

export function mirrorPosition(
  grid: GridState,
  position: Coordinate,
): Coordinate {
  return {
    row: grid.rows - 1 - position.row,
    col: grid.cols - 1 - position.col,
  };
}

export function toggleSymmetricBlock(
  grid: GridState,
  position: Coordinate = grid.selected,
  symmetry = true,
): GridState {
  const cell = getCell(grid, position);

  if (!cell) {
    return grid;
  }

  const updated = toggleBlock(grid, position);

  if (!symmetry) {
    return updated;
  }

  const mirror = mirrorPosition(grid, position);

  if (samePosition(position, mirror)) {
    return updated;
  }

  const mirrorCell = getCell(updated, mirror);

  if (!mirrorCell || mirrorCell.blocked === !cell.blocked) {
    return updated;
  }

  return replaceCell(updated, mirror, {
    ...emptyCell(),
    blocked: !cell.blocked,
  });
}

export function setCellColor(
  grid: GridState,
  color: string | null,
): GridState {
  const cell = getCell(grid, grid.selected);

  if (!cell || cell.blocked) {
    return grid;
  }

  if (color !== null && !/^#[0-9A-Fa-f]{6}$/.test(color)) {
    throw new Error("Invalid hexadecimal color");
  }

  const normalized = color?.toUpperCase() ?? null;

  if (cell.color === normalized) {
    return grid;
  }

  return replaceCell(grid, grid.selected, {
    ...cell,
    color: normalized,
  });
}

export function toggleCircle(grid: GridState): GridState {
  const cell = getCell(grid, grid.selected);

  if (!cell || cell.blocked) {
    return grid;
  }

  return replaceCell(grid, grid.selected, {
    ...cell,
    circled: !cell.circled,
  });
}

export function setRebus(
  grid: GridState,
  answer: string,
): GridState {
  const cell = getCell(grid, grid.selected);

  if (!cell || cell.blocked) {
    return grid;
  }

  if (!/^[A-Za-z]*$/.test(answer)) {
    throw new Error("Rebus must contain only ASCII letters");
  }

  const normalized = answer.toUpperCase();

  if (cell.answer === normalized) {
    return grid;
  }

  return replaceCell(grid, grid.selected, {
    ...cell,
    answer: normalized,
  });
}

export function clearAnswers(grid: GridState): GridState {
  let changed = false;

  const cells = grid.cells.map((row) => {
    if (row.every((cell) => cell.answer === "")) {
      return row;
    }

    changed = true;

    return row.map((cell) =>
      cell.answer === ""
        ? cell
        : { ...cell, answer: "" },
    );
  });

  return changed ? { ...grid, cells } : grid;
}

export function resizeGrid(
  grid: GridState,
  rows: number,
  cols: number,
): GridState {
  if (rows === grid.rows && cols === grid.cols) {
    return grid;
  }

  const resized = createGrid(rows, cols);

  return {
    ...resized,
    direction: grid.direction,
    selected: {
      row: Math.min(grid.selected.row, rows - 1),
      col: Math.min(grid.selected.col, cols - 1),
    },
    cells: resized.cells.map((row, r) =>
      row.map((cell, c) => grid.cells[r]?.[c] ?? cell),
    ),
  };
}

export function resetGrid(grid: GridState): GridState {
  return createGrid(grid.rows, grid.cols);
}

export function hasRotationalSymmetry(
  grid: GridState,
): boolean {
  return grid.cells.every((row, r) =>
    row.every((cell, c) =>
      cell.blocked === getCell(
        grid,
        mirrorPosition(grid, { row: r, col: c }),
      )?.blocked,
    ),
  );
}

export function enforceRotationalSymmetry(
  grid: GridState,
): GridState {
  if (hasRotationalSymmetry(grid)) {
    return grid;
  }

  return {
    ...grid,
    cells: grid.cells.map((row, r) =>
      row.map((cell, c) => {
        const mirror = getCell(
          grid,
          mirrorPosition(grid, { row: r, col: c }),
        );

        if (!cell.blocked && mirror?.blocked) {
          return {
            ...emptyCell(),
            blocked: true,
          };
        }

        return cell;
      }),
    ),
  };
}

export function countSymmetryConflicts(
  grid: GridState,
): number {
  let count = 0;

  grid.cells.forEach((row, r) => {
    row.forEach((cell, c) => {
      const mirror = getCell(
        grid,
        mirrorPosition(grid, { row: r, col: c }),
      );

      if (
        !cell.blocked &&
        mirror?.blocked &&
        (
          cell.answer !== "" ||
          cell.color !== null ||
          cell.circled
        )
      ) {
        count++;
      }
    });
  });

  return count;
}
