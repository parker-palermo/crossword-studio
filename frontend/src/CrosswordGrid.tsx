import { useMemo, useRef } from "react";

import type {
  CSSProperties,
  KeyboardEvent,
} from "react";

import {
  cellNumbers,
  extractEntries,
  getRun,
  samePosition,
  selectCell,
  toggleBlock,
} from "./grid";

import type { GridState } from "./grid";
import { handleGridKey, isEditorKey } from "./keyboard";

interface Props {
  grid: GridState;
  onChange: (grid: GridState) => void;
}

export default function CrosswordGrid({
  grid,
  onChange,
}: Props) {
  const container = useRef<HTMLDivElement>(null);

  const numbers = useMemo(
    () => cellNumbers(extractEntries(grid)),
    [grid],
  );

  const activeRun = getRun(
    grid,
    grid.selected,
    grid.direction,
  );

  function onKeyDown(
    event: KeyboardEvent<HTMLDivElement>,
  ) {
    if (
      event.metaKey ||
      event.ctrlKey ||
      event.altKey ||
      event.nativeEvent.isComposing ||
      !isEditorKey(event.key)
    ) {
      return;
    }

    event.preventDefault();
    onChange(handleGridKey(grid, event.key));
  }

  const style: CSSProperties = {
    gridTemplateColumns: `repeat(${grid.cols}, minmax(0, 1fr))`,
  };

  return (
    <div
      ref={container}
      className="crossword-grid"
      style={style}
      role="group"
      aria-label="Crossword grid"
      tabIndex={0}
      onKeyDown={onKeyDown}
    >
      {grid.cells.flatMap((row, r) =>
        row.map((cell, c) => {
          const position = { row: r, col: c };

          const selected = samePosition(
            grid.selected,
            position,
          );

          const highlighted = activeRun.some(
            (current) => samePosition(current, position),
          );

          const number = numbers.get(`${r},${c}`);

          const classes = [
            "crossword-cell",
            cell.blocked ? "blocked" : "",
            highlighted ? "highlighted" : "",
            selected ? "selected" : "",
          ].filter(Boolean).join(" ");

          return (
            <button
              type="button"
              key={`${r},${c}`}
              className={classes}
              tabIndex={-1}
              aria-pressed={selected}
              aria-label={
                `Row ${r + 1}, column ${c + 1}, ` +
                (cell.blocked
                  ? "black square"
                  : cell.answer || "empty")
              }
              onClick={() => {
                onChange(selectCell(grid, position));
                container.current?.focus();
              }}
              onContextMenu={(event) => {
                event.preventDefault();
                onChange(toggleBlock(grid, position));
                container.current?.focus();
              }}
            >
              {!cell.blocked && (
                <>
                  {number !== undefined && (
                    <span className="cell-number">
                      {number}
                    </span>
                  )}
                  <span className="cell-answer">
                    {cell.answer}
                  </span>
                </>
              )}
            </button>
          );
        }),
      )}
    </div>
  );
}
