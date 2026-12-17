import type { components } from "./schema";

// Types come from the API's schema (decision 007). Run `python run.py types` after changing the API.
export type Find = components["schemas"]["Find"];
export type Finds = components["schemas"]["Finds"];
export type Me = components["schemas"]["Me"];
export type MeChange = components["schemas"]["MeChange"];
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

/** The API's address, under the screens' own base path: `/vendor/api/...` (decision 020). */
export function api(path: string): string {
  return `${import.meta.env.BASE_URL}api/${path}`;
}

async function request(method: "GET" | "POST" | "PATCH", path: string, body?: unknown): Promise<Response> {
  const init: RequestInit = { method };
  if (body !== undefined) {
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify(body);
  }
  const response = await fetch(path, init);
  if (!response.ok) {
    let code = "error";
    let message = `${method} ${path} answered ${response.status}`;
    try {
      const answer = (await response.json()) as { code?: unknown; message?: unknown };
      if (typeof answer.code === "string") code = answer.code;
      if (typeof answer.message === "string") message = answer.message;
    } catch {
      // Not JSON, such as a proxy's page while the server wakes up.
    }
    throw new ApiError(response.status, code, message);
  }
  return response;
}

async function getJson<T>(path: string): Promise<T> {
  return (await (await request("GET", path)).json()) as T;
}

/** Ask the API if it is running. Throws if it does not answer with 200. */
export const getHealth = () => getJson<Health>(api("health"));
export const getFinds = () => getJson<Finds>(api("finds"));
export const getSources = () => getJson<Sources>(api("sources"));

/** True when an answer means there is no live session: log in again. */
export function isLoggedOut(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

/** Who is logged in, or null when nobody is. */
export async function getMe(): Promise<Me | null> {
  try {
    return await getJson<Me>(api("me"));
  } catch (error) {
    if (isLoggedOut(error)) return null;
    throw error;
  }
}

/** Start a session. A wrong user, a wrong password and a locked account all throw `wrong_login`. */
export async function logIn(username: string, password: string): Promise<Me> {
  return (await (await request("POST", api("login"), { username, password })).json()) as Me;
}

/** Change your own money, password, or both. Returns the account as it is now. */
export async function changeMe(change: MeChange): Promise<Me> {
  return (await (await request("PATCH", api("me"), change)).json()) as Me;
}

/** End this browser's session. Already logged out counts as done. */
export async function logOut(): Promise<void> {
  try {
    await request("POST", api("logout"));
  } catch (error) {
    if (!isLoggedOut(error)) throw error;
  }
}

/**
 * True when the error looks like a server that is still waking up: no answer at all, or the
 * "bad gateway", "unavailable" and "timeout" answers a sleeping Render service gives.
 */
export function isWakingUp(error: unknown): boolean {
  if (error instanceof ApiError) return [502, 503, 504].includes(error.status);
  return error instanceof TypeError; // fetch could not reach the server
}

/** About 90 seconds of retries at the usual 3-second pause: Render's wake-up time. */
const WAKE_RETRIES = 30;

/** Retry a query only while the server looks like it is waking up. */
export function retryWhileWaking(failures: number, error: unknown): boolean {
  return isWakingUp(error) && failures < WAKE_RETRIES;
}
