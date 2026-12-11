export interface HealthResponse {
  status: "ok";
  application: "crossword-studio";
  version: string;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function requestJson(
  path: string,
  options?: RequestInit,
): Promise<unknown> {
  const response = await fetch(`/api${path}`, options);

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `Request failed: HTTP ${response.status}`,
    );
  }

  return response.json();
}

export function parseHealth(value: unknown): HealthResponse {
  if (
    typeof value !== "object" ||
    value === null ||
    !("status" in value) ||
    !("application" in value) ||
    !("version" in value) ||
    value.status !== "ok" ||
    value.application !== "crossword-studio" ||
    typeof value.version !== "string"
  ) {
    throw new Error("Invalid backend health response");
  }

  return {
    status: value.status,
    application: value.application,
    version: value.version,
  };
}

export async function getHealth(
  signal?: AbortSignal,
): Promise<HealthResponse> {
  return parseHealth(
    await requestJson("/health", { signal }),
  );
}
