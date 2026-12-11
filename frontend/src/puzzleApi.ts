import { requestJson } from "./api";

import {
  parseSavedPuzzle,
  parseSummary,
  parseValidation,
} from "./puzzle";

import type {
  PuzzleDocument,
  PuzzleSummary,
  SavedPuzzle,
  ValidationReport,
} from "./puzzle";

function jsonOptions(
  method: "POST" | "PUT",
  body: unknown,
  signal?: AbortSignal,
): RequestInit {
  return {
    method,
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
    signal,
  };
}

export async function listPuzzles(
  signal?: AbortSignal,
): Promise<PuzzleSummary[]> {
  const data = await requestJson(
    "/puzzles",
    { signal },
  );

  if (!Array.isArray(data)) {
    throw new Error("Invalid puzzle library response");
  }

  return data.map(parseSummary);
}

export async function openPuzzle(
  id: string,
  signal?: AbortSignal,
): Promise<SavedPuzzle> {
  return parseSavedPuzzle(
    await requestJson(
      `/puzzles/${encodeURIComponent(id)}`,
      { signal },
    ),
  );
}

export async function savePuzzle(
  puzzle: PuzzleDocument,
  id: string | null,
): Promise<SavedPuzzle> {
  const path =
    id === null
      ? "/puzzles/save"
      : `/puzzles/${encodeURIComponent(id)}`;

  const method = id === null ? "POST" : "PUT";

  return parseSavedPuzzle(
    await requestJson(
      path,
      jsonOptions(method, { puzzle }),
    ),
  );
}

export async function validatePuzzle(
  puzzle: PuzzleDocument,
  signal?: AbortSignal,
  checkSymmetry?: boolean,
): Promise<ValidationReport> {
  return parseValidation(
    await requestJson(
      "/validate",
      jsonOptions(
        "POST",
        checkSymmetry === undefined
          ? { puzzle }
          : { puzzle, check_symmetry: checkSymmetry },
        signal,
      ),
    ),
  );
}
