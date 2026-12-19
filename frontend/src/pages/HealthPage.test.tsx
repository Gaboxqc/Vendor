import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { HealthPage } from "./HealthPage";

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <HealthPage />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("HealthPage", () => {
  it("shows the answer from /vendor/api/health", async () => {
    const fetchMock = vi.fn<typeof fetch>(async () =>
      Response.json({ status: "ok", database: "ok" }),
    );
    vi.stubGlobal("fetch", fetchMock);

    renderPage();

    expect(await screen.findByText("El servidor responde: ok")).toBeDefined();
    expect(screen.getByText("La base de datos responde.")).toBeDefined();
    expect(fetchMock).toHaveBeenCalledWith("/vendor/api/health", { method: "GET", credentials: "include" });
  });

  it("says so when the database does not answer", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>(async () => Response.json({ status: "ok", database: "down" })),
    );

    renderPage();

    expect(await screen.findByText("La base de datos no responde.")).toBeDefined();
  });

  it("says it is asking while it waits", () => {
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(() => new Promise<Response>(() => {})));

    renderPage();

    expect(screen.getByText("Consultando el servidor…")).toBeDefined();
  });

  it("says so when the API fails", async () => {
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(async () => new Response(null, { status: 503 })));

    renderPage();

    expect(await screen.findByText("No se pudo contactar el servidor.")).toBeDefined();
  });
});
