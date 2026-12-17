import type { components } from "./schema";

// Types come from the API's schema (decision 007). Run `python run.py types` after changing the API.
export type Find = components["schemas"]["Find"];
export type Finds = components["schemas"]["Finds"];
export type LocalPrice = components["schemas"]["Price"];
export type Site = components["schemas"]["Site"];
export type Sources = components["schemas"]["Sources"];

export type Health = {
  status: string;
  database: "ok" | "down";
};

/** An answer from the API that was not 200. `code` comes from the error body when there is one. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    let code = "error";
    let message = `GET ${path} answered ${response.status}`;
    try {
      const body = (await response.json()) as { code?: unknown; message?: unknown };
      if (typeof body.code === "string") code = body.code;
      if (typeof body.message === "string") message = body.message;
    } catch {
      // Not JSON, such as a proxy's page while the server wakes up.
    }
    throw new ApiError(response.status, code, message);
  }
  return (await response.json()) as T;
}

/** Ask the API if it is running. Throws if it does not answer with 200. */
export const getHealth = () => getJson<Health>("/api/health");
export const getFinds = () => getJson<Finds>("/api/finds");
export const getSources = () => getJson<Sources>("/api/sources");

/**
 * True when the error looks like a server that is still waking up: no answer at all, or the
 * "bad gateway", "unavailable" and "timeout" answers a sleeping Render service gives.
 */
export function isWakingUp(error: unknown): boolean {
  if (error instanceof ApiError) return [502, 503, 504].includes(error.status);
  return error instanceof TypeError; // fetch could not reach the server
}
