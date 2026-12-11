import { useState } from "react";
import type { FormEvent } from "react";

import { getCell } from "./grid";
import type { GridState } from "./grid";

import {
  clearAnswers,
  resetGrid,
  resizeGrid,
  setCellColor,
  setRebus,
  toggleCircle,
  toggleSymmetricBlock,
} from "./gridTools";

interface Props {
  grid: GridState;
  onChange: (grid: GridState) => void;
  symmetry: boolean;
  onSymmetryChange: (enabled: boolean) => void;
  canUndo: boolean;
  canRedo: boolean;
  onUndo: () => void;
  onRedo: () => void;
}

const COLORS = [
  "#FFC0CB",
  "#AED6F1",
  "#B8E0B5",
  "#FFF0A3",
  "#D7C2F0",
  "#FFD2A6",
];

export default function GridToolbar({
  grid,
  onChange,
  symmetry,
  onSymmetryChange,
  canUndo,
  canRedo,
  onUndo,
  onRedo,
}: Props) {
  const cell = getCell(grid, grid.selected);
  const open = cell !== undefined && !cell.blocked;

  const [customColor, setCustomColor] = useState("#FFC0CB");
  const [rows, setRows] = useState(String(grid.rows));
  const [cols, setCols] = useState(String(grid.cols));
  const [dimensionError, setDimensionError] = useState("");
  const [rebus, setRebusText] = useState("");
  const [rebusError, setRebusError] = useState("");

  function resize(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const r = Number(rows);
    const c = Number(cols);

    if (
      !Number.isInteger(r) ||
      !Number.isInteger(c) ||
      r < 1 ||
      c < 1 ||
      r > 50 ||
      c > 50
    ) {
      setDimensionError("Dimensions must be integers from 1 to 50.");
      return;
    }

    if (
      (r < grid.rows || c < grid.cols) &&
      !window.confirm(
        "Shrinking may remove cells. Continue?",
      )
    ) {
      return;
    }

    setDimensionError("");
    onChange(resizeGrid(grid, r, c));
  }

  function applyRebus(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!/^[A-Za-z]*$/.test(rebus)) {
      setRebusError("Use letters A–Z only.");
      return;
    }

    setRebusError("");
    onChange(setRebus(grid, rebus));
    setRebusText("");
  }

  return (
    <div className="construction-toolbar">
      <div className="tool-group">
        <h3>Editing</h3>

        <div className="tool-row">
          <button
            type="button"
            disabled={!canUndo}
            onClick={onUndo}
            title="Undo (Cmd/Ctrl+Z)"
          >
            Undo
          </button>

          <button
            type="button"
            disabled={!canRedo}
            onClick={onRedo}
            title="Redo (Cmd/Ctrl+Shift+Z)"
          >
            Redo
          </button>

          <button
            type="button"
            onClick={() =>
              onChange(toggleSymmetricBlock(
                grid,
                grid.selected,
                symmetry,
              ))
            }
          >
            Toggle block
          </button>
        </div>

        <label className="symmetry-option">
          <input
            type="checkbox"
            checked={symmetry}
            onChange={(event) =>
              onSymmetryChange(event.target.checked)
            }
          />
          Rotational symmetry
        </label>
      </div>

      <div className="tool-group">
        <h3>Cell formatting</h3>

        <div className="tool-row">
          {COLORS.map((color) => (
            <button
              type="button"
              key={color}
              disabled={!open}
              className="color-swatch"
              style={{ backgroundColor: color }}
              aria-label={`Highlight ${color}`}
              title={color}
              aria-pressed={cell?.color === color}
              onClick={() =>
                onChange(setCellColor(grid, color))
              }
            />
          ))}

          <button
            type="button"
            disabled={!open}
            onClick={() =>
              onChange(setCellColor(grid, null))
            }
          >
            No color
          </button>
        </div>

        <div className="tool-row">
          <label className="custom-color">
            <span>Custom</span>
            <input
              type="color"
              aria-label="Custom highlight color"
              value={customColor}
              onChange={(event) =>
                setCustomColor(event.target.value)
              }
            />
          </label>

          <button
            type="button"
            disabled={!open}
            onClick={() =>
              onChange(setCellColor(grid, customColor))
            }
          >
            Apply
          </button>

          <button
            type="button"
            disabled={!open}
            aria-pressed={cell?.circled ?? false}
            onClick={() =>
              onChange(toggleCircle(grid))
            }
          >
            {cell?.circled ? "Remove circle" : "Circle"}
          </button>
        </div>

        <form className="tool-row" onSubmit={applyRebus}>
          <input
            className="rebus-input"
            aria-label="Rebus answer"
            placeholder="Rebus"
            value={rebus}
            disabled={!open}
            onChange={(event) =>
              setRebusText(event.target.value)
            }
          />

          <button type="submit" disabled={!open}>
            Set rebus
          </button>
        </form>

        {rebusError && (
          <p className="tool-error" role="alert">
            {rebusError}
          </p>
        )}
      </div>

      <div className="tool-group">
        <h3>Grid dimensions</h3>

        <form onSubmit={resize}>
          <div className="tool-row">
            <label className="dimension-field">
              Rows
              <input
                type="number"
                min="1"
                max="50"
                step="1"
                required
                value={rows}
                onChange={(event) =>
                  setRows(event.target.value)
                }
              />
            </label>

            <label className="dimension-field">
              Columns
              <input
                type="number"
                min="1"
                max="50"
                step="1"
                required
                value={cols}
                onChange={(event) =>
                  setCols(event.target.value)
                }
              />
            </label>

            <button type="submit">Resize</button>
          </div>

          <p className="muted">
            Current: {grid.rows} × {grid.cols}
          </p>
        </form>

        {dimensionError && (
          <p className="tool-error" role="alert">
            {dimensionError}
          </p>
        )}
      </div>

      <div className="tool-group">
        <h3>Clear grid</h3>

        <div className="tool-row">
          <button
            type="button"
            onClick={() => {
              if (window.confirm("Clear all answers?")) {
                onChange(clearAnswers(grid));
              }
            }}
          >
            Clear answers
          </button>

          <button
            type="button"
            className="danger-button"
            onClick={() => {
              if (window.confirm("Reset the entire grid?")) {
                onChange(resetGrid(grid));
              }
            }}
          >
            Reset grid
          </button>
        </div>
      </div>
    </div>
  );
}
