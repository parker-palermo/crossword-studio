export type Direction = "across" | "down";

export interface Cell {
  answer: string;
  blocked: boolean;
  color: string | null;
  circled: boolean;
}

export interface Coordinate {
  row: number;
  col: number;
}

export interface GridState {
  rows: number;
  cols: number;
  cells: Cell[][];
  selected: Coordinate;
  direction: Direction;
}

export interface GridEntry {
  number: number;
  direction: Direction;
  start: Coordinate;
  cells: Coordinate[];
  pattern: string;
}

export function emptyCell(): Cell {
  return {
    answer: "",
    blocked: false,
    color: null,
    circled: false,
  };
}

export function createGrid(
  rows = 15,
  cols = 15,
): GridState {
  if (
    !Number.isInteger(rows) ||
    !Number.isInteger(cols) ||
    rows < 1 ||
    cols < 1 ||
    rows * cols > 100_000
  ) {
    throw new Error("Invalid grid dimensions");
  }

  return {
    rows,
    cols,
    cells: Array.from(
      { length: rows },
      () => Array.from({ length: cols }, emptyCell),
    ),
    selected: { row: 0, col: 0 },
    direction: "across",
  };
}

export function getCell(
  grid: GridState,
  position: Coordinate,
): Cell | undefined {
  return grid.cells[position.row]?.[position.col];
}

export function samePosition(
  a: Coordinate,
  b: Coordinate,
): boolean {
  return a.row === b.row && a.col === b.col;
}

export function isOpen(
  grid: GridState,
  position: Coordinate,
): boolean {
  const cell = getCell(grid, position);
  return cell !== undefined && !cell.blocked;
}

export function opposite(
  direction: Direction,
): Direction {
  return direction === "across" ? "down" : "across";
}

export function switchDirection(grid: GridState): GridState {
  return {
    ...grid,
    direction: opposite(grid.direction),
  };
}

export function selectCell(
  grid: GridState,
  position: Coordinate,
): GridState {
  if (!getCell(grid, position)) {
    return grid;
  }

  if (samePosition(grid.selected, position)) {
    return switchDirection(grid);
  }

  return {
    ...grid,
    selected: position,
  };
}

export function replaceCell(
  grid: GridState,
  position: Coordinate,
  cell: Cell,
): GridState {
  if (!getCell(grid, position)) {
    return grid;
  }

  return {
    ...grid,
    cells: grid.cells.map((row, r) =>
      r === position.row
        ? row.map((old, c) =>
            c === position.col ? cell : old,
          )
        : row,
    ),
  };
}

export function toggleBlock(
  grid: GridState,
  position: Coordinate = grid.selected,
): GridState {
  const cell = getCell(grid, position);

  if (!cell) {
    return grid;
  }

  return replaceCell(
    { ...grid, selected: position },
    position,
    {
      ...emptyCell(),
      blocked: !cell.blocked,
    },
  );
}

function offset(
  position: Coordinate,
  direction: Direction,
  amount: number,
): Coordinate {
  return {
    row: position.row + (direction === "down" ? amount : 0),
    col: position.col + (direction === "across" ? amount : 0),
  };
}

export function moveCursor(
  grid: GridState,
  direction: Direction,
  amount: -1 | 1,
  skipBlocks = false,
): GridState {
  let position = offset(grid.selected, direction, amount);

  while (getCell(grid, position)) {
    if (!skipBlocks || isOpen(grid, position)) {
      return {
        ...grid,
        selected: position,
        direction,
      };
    }

    position = offset(position, direction, amount);
  }

  return {
    ...grid,
    direction,
  };
}

export function enterLetter(
  grid: GridState,
  letter: string,
): GridState {
  if (!/^[A-Za-z]$/.test(letter)) {
    return grid;
  }

  const cell = getCell(grid, grid.selected);

  if (!cell || cell.blocked) {
    return grid;
  }

  const updated = replaceCell(grid, grid.selected, {
    ...cell,
    answer: letter.toUpperCase(),
  });

  return moveCursor(
    updated,
    updated.direction,
    1,
    true,
  );
}

export function clearCell(grid: GridState): GridState {
  const cell = getCell(grid, grid.selected);

  if (!cell || cell.blocked || cell.answer === "") {
    return grid;
  }

  return replaceCell(grid, grid.selected, {
    ...cell,
    answer: "",
  });
}

export function backspace(grid: GridState): GridState {
  const cell = getCell(grid, grid.selected);

  if (!cell || cell.blocked) {
    return grid;
  }

  if (cell.answer !== "") {
    return clearCell(grid);
  }

  return clearCell(
    moveCursor(grid, grid.direction, -1, true),
  );
}

export function getRun(
  grid: GridState,
  position: Coordinate,
  direction: Direction,
): Coordinate[] {
  if (!isOpen(grid, position)) {
    return [];
  }

  let start = position;

  while (isOpen(grid, offset(start, direction, -1))) {
    start = offset(start, direction, -1);
  }

  const cells: Coordinate[] = [];

  for (
    let current = start;
    isOpen(grid, current);
    current = offset(current, direction, 1)
  ) {
    cells.push(current);
  }

  return cells;
}

export function extractEntries(
  grid: GridState,
): GridEntry[] {
  const entries: GridEntry[] = [];
  let number = 0;

  for (let row = 0; row < grid.rows; row++) {
    for (let col = 0; col < grid.cols; col++) {
      const start = { row, col };

      if (!isOpen(grid, start)) {
        continue;
      }

      const directions = (
        ["across", "down"] as const
      ).filter(
        (direction) =>
          !isOpen(grid, offset(start, direction, -1)) &&
          isOpen(grid, offset(start, direction, 1)),
      );

      if (directions.length === 0) {
        continue;
      }

      number++;

      for (const direction of directions) {
        const cells = getRun(grid, start, direction);

        entries.push({
          number,
          direction,
          start,
          cells,
          pattern: cells
            .map((position) =>
              getCell(grid, position)?.answer || ".",
            )
            .join(""),
        });
      }
    }
  }

  return entries;
}

export function cellNumbers(
  entries: GridEntry[],
): Map<string, number> {
  return new Map(
    entries.map((entry) => [
      `${entry.start.row},${entry.start.col}`,
      entry.number,
    ]),
  );
}
