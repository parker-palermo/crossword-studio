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
} from "./grid";

import type { GridState } from "./grid";
import { handleGridKey, isEditorKey } from "./keyboard";
import { toggleSymmetricBlock } from "./gridTools";

interface Props {
  grid: GridState;
  onChange: (grid: GridState) => void;
  symmetry: boolean;
  onUndo: () => void;
  onRedo: () => void;
}

export default function CrosswordGrid({
  grid,
  onChange,
  symmetry,
  onUndo,
  onRedo,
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
      (event.metaKey || event.ctrlKey) &&
      !event.altKey &&
      !event.nativeEvent.isComposing &&
      event.key.toLowerCase() === "z"
    ) {
      event.preventDefault();

      if (event.shiftKey) {
        onRedo();
      } else {
        onUndo();
      }

      return;
    }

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
    if (event.key === "." || event.key === "#") {
      onChange(
        toggleSymmetricBlock(grid, grid.selected, symmetry),
      );
      return;
    }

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
            cell.circled ? "circled" : "",
            cell.color !== null ? "custom-highlight" : "",
          ].filter(Boolean).join(" ");

          return (
            <button
              type="button"
              key={`${r},${c}`}
              className={classes}
              style={
                cell.color && !cell.blocked
                  ? { backgroundColor: cell.color }
                  : undefined
              }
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
                onChange(
                  toggleSymmetricBlock(grid, position, symmetry),
                );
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
                  {cell.circled && (
                    <span className="cell-circle" aria-hidden="true" />
                  )}
                  <span
                    className={
                      cell.answer.length > 1
                        ? "cell-answer rebus-answer"
                        : "cell-answer"
                    }
                    style={
                      cell.answer.length > 2
                        ? {
                            fontSize:
                              `${Math.max(6, 27 / cell.answer.length)}px`,
                          }
                        : undefined
                    }
                  >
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
