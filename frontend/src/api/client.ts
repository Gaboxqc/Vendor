export type Health = {
  status: string;
  database: "ok" | "down";
};

/** Ask the API if it is running. Throws if it does not answer with 200. */
export async function getHealth(): Promise<Health> {
  const response = await fetch("/api/health");
  if (!response.ok) {
    throw new Error(`GET /api/health answered ${response.status}`);
  }
  return (await response.json()) as Health;
}
