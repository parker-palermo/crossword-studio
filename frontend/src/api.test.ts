import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  getHealth,
  parseHealth,
  requestJson,
} from "./api";

const healthy = {
  status: "ok",
  application: "crossword-studio",
  version: "0.1.0",
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("Health response validation", () => {
  it("accepts a valid response", () => {
    expect(parseHealth(healthy)).toEqual(healthy);
  });

  it.each([
    null,
    undefined,
    [],
    {},
    "ok",
    { ...healthy, status: "error" },
    { ...healthy, application: "other" },
    { ...healthy, version: 123 },
  ])("rejects malformed responses: %j", (value) => {
    expect(() => parseHealth(value)).toThrow(
      "Invalid backend health response",
    );
  });
});

describe("HTTP client", () => {
  it("requests the backend health endpoint", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(healthy)),
    );

    vi.stubGlobal("fetch", fetchMock);

    expect(await getHealth()).toEqual(healthy);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/health",
      { signal: undefined },
    );
  });

  it("forwards cancellation signals", async () => {
    const controller = new AbortController();

    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(healthy)),
    );

    vi.stubGlobal("fetch", fetchMock);

    await getHealth(controller.signal);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/health",
      { signal: controller.signal },
    );
  });

  it("rejects failed HTTP requests", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("Unavailable", { status: 503 }),
      ),
    );

    await expect(requestJson("/health")).rejects.toBeInstanceOf(
      ApiError,
    );
  });

  it("preserves HTTP error codes", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("Not found", { status: 404 }),
      ),
    );

    await expect(requestJson("/missing")).rejects.toMatchObject({
      status: 404,
    });
  });

  it("rejects network failures", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(
        new Error("Network unavailable"),
      ),
    );

    await expect(getHealth()).rejects.toThrow(
      "Network unavailable",
    );
  });

  it("rejects malformed backend data", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("{}")),
    );

    await expect(getHealth()).rejects.toThrow(
      "Invalid backend health response",
    );
  });
});
