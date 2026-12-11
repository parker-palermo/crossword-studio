import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from "vitest";

import { createGrid } from "./grid";
import { toDocument } from "./puzzle";

import {
  listPuzzles,
  openPuzzle,
  savePuzzle,
  validatePuzzle,
} from "./puzzleApi";

const puzzle = toDocument(
  createGrid(3, 3),
  "Example",
  "Author",
);

const summary = {
  id: "example-id",
  title: "Example",
  author: "Author",
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

const saved = { summary, puzzle };

function mockResponse(data: unknown, status = 200) {
  const mock = vi.fn().mockResolvedValue(
    new Response(JSON.stringify(data), { status }),
  );

  vi.stubGlobal("fetch", mock);

  return mock;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("Puzzle persistence API", () => {
  it("lists saved puzzles", async () => {
    const mock = mockResponse([summary]);

    expect(await listPuzzles()).toEqual([summary]);

    expect(mock).toHaveBeenCalledWith(
      "/api/puzzles",
      { signal: undefined },
    );
  });

  it("rejects malformed library responses", async () => {
    mockResponse({});
    await expect(listPuzzles()).rejects.toThrow();
  });

  it("retrieves a saved puzzle", async () => {
    const mock = mockResponse(saved);

    expect(await openPuzzle(summary.id)).toEqual(saved);

    expect(mock).toHaveBeenCalledWith(
      "/api/puzzles/example-id",
      { signal: undefined },
    );
  });

  it("escapes puzzle identifiers", async () => {
    const mock = mockResponse(saved);

    await openPuzzle("example/id");

    expect(mock).toHaveBeenCalledWith(
      "/api/puzzles/example%2Fid",
      { signal: undefined },
    );
  });

  it("saves new puzzles atomically", async () => {
    const mock = mockResponse(saved, 201);

    expect(await savePuzzle(puzzle, null))
      .toEqual(saved);

    expect(mock).toHaveBeenCalledTimes(1);

    expect(mock).toHaveBeenCalledWith(
      "/api/puzzles/save",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ puzzle }),
      }),
    );
  });

  it("updates existing puzzles", async () => {
    const mock = mockResponse(saved);

    await savePuzzle(puzzle, summary.id);

    expect(mock).toHaveBeenCalledWith(
      "/api/puzzles/example-id",
      expect.objectContaining({
        method: "PUT",
        body: JSON.stringify({ puzzle }),
      }),
    );
  });

  it("propagates failed saves", async () => {
    mockResponse({}, 500);

    await expect(savePuzzle(puzzle, null))
      .rejects.toMatchObject({ status: 500 });
  });

  it("propagates missing puzzle errors", async () => {
    mockResponse({}, 404);

    await expect(openPuzzle("missing"))
      .rejects.toMatchObject({ status: 404 });
  });

  it("validates unsaved crossword documents", async () => {
    const report = {
      valid: true,
      ready: false,
      error_count: 0,
      warning_count: 0,
      issues: [],
    };

    const mock = mockResponse(report);

    expect(await validatePuzzle(puzzle)).toEqual(report);

    expect(mock).toHaveBeenCalledWith(
      "/api/validate",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ puzzle }),
      }),
    );
  });

  it("forwards validation cancellation signals", async () => {
    const controller = new AbortController();

    const mock = mockResponse({
      valid: true,
      ready: true,
      error_count: 0,
      warning_count: 0,
      issues: [],
    });

    await validatePuzzle(puzzle, controller.signal);

    expect(mock).toHaveBeenCalledWith(
      "/api/validate",
      expect.objectContaining({
        signal: controller.signal,
      }),
    );
  });
});

describe("Configurable symmetry validation", () => {
  it.each([true, false])(
    "passes symmetry preference %s to the backend",
    async (checkSymmetry) => {
      const mock = mockResponse({
        valid: true,
        ready: false,
        error_count: 0,
        warning_count: 0,
        issues: [],
      });

      await validatePuzzle(
        puzzle,
        undefined,
        checkSymmetry,
      );

      expect(mock).toHaveBeenCalledWith(
        "/api/validate",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({
            puzzle,
            check_symmetry: checkSymmetry,
          }),
        }),
      );
    },
  );
});
