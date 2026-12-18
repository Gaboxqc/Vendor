import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Find, Sources } from "../api/client";
import { ComprarPage } from "./ComprarPage";

// The first example in requirements.md: $99, 1.2 lb, cheapest local price C$6,500.
const charge: Find = {
  product_id: 12,
  name: "JBL Charge 6",
  amazon_usd: "99.00",
  shipping_usd: "8.40",
  weight_lb: "1.20",
  weight_source: "estimate",
  max_usd: "119.82",
  sell_nio: "5980.00",
  profit_usd: "52.88",
  deal_url: "https://www.dealnews.com/jbl-charge-6",
  deal_seen_at: "2026-12-17T14:05:00Z",
  prices: [
    {
      source: "Siman",
      price_nio: "6500.00",
      seen_on: "2026-12-16",
      url: "https://www.siman.com/ni/jbl-charge-6",
      shop_item_id: 88,
      mine: false,
    },
    {
      source: "Walmart",
      price_nio: "6899.00",
      seen_on: "2026-12-15",
      url: "https://www.walmart.com.ni/jbl-charge-6",
      shop_item_id: 91,
      mine: false,
    },
  ],
};

const phone: Find = {
  ...charge,
  product_id: 20,
  name: "Samsung Galaxy A57 128GB",
  amazon_usd: "200.00",
  shipping_usd: "35.00",
  weight_lb: null,
  weight_source: null,
  max_usd: "203.75",
  sell_nio: "11040.00",
  profit_usd: "21.00",
  prices: [
    {
      source: "Walmart",
      price_nio: "12000.00",
      seen_on: "2026-12-16",
      url: "javascript:alert(1)",
      shop_item_id: 95,
      mine: false,
    },
  ],
};

const allGood: Sources = {
  sites: [
    {
      site: "DealNews",
      last_run: { started: "2026-12-17T14:00:00Z", ended: null, ok: true, count: 40, message: "" },
      last_good_read: "2026-12-17T14:00:00Z",
    },
  ],
};

type Answer = Response | (() => Response | Promise<Response>);

/** A fake fetch that answers /vendor/api/finds and /vendor/api/sources. Each list is used in order, the last
 * answer repeating. */
function stubApi(finds: Answer[], sources: Answer[] = [Response.json(allGood)]) {
  const queues: Record<string, Answer[]> = { "/vendor/api/finds": finds, "/vendor/api/sources": sources };
  const fetchMock = vi.fn<typeof fetch>(async (input) => {
    const queue = queues[String(input)];
    if (!queue) throw new Error(`unexpected request ${String(input)}`);
    const next = queue.length > 1 ? queue.shift() : queue[0];
    if (!next) throw new Error("no answer");
    const response = typeof next === "function" ? await next() : next;
    return response.clone();
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function renderPage(props: Parameters<typeof ComprarPage>[0] = {}) {
  const client = new QueryClient();
  render(
    <QueryClientProvider client={client}>
      <ComprarPage retryDelayMs={1} {...props} />
    </QueryClientProvider>,
  );
}

const never = () => new Promise<Response>(() => {});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("ComprarPage states", () => {
  it("says it is looking while it waits", () => {
    stubApi([never]);
    renderPage();
    expect(screen.getByText("Buscando ofertas…")).toBeDefined();
  });

  it("says the server is waking up when the answer is slow", async () => {
    stubApi([never]);
    renderPage({ wakeAfterMs: 10 });
    expect(await screen.findByText("Despertando el servidor. Puede tardar un minuto…")).toBeDefined();
  });

  it("keeps asking while the server answers 503, then shows the list", async () => {
    const fetchMock = stubApi([
      new Response("waking", { status: 503 }),
      new Response(null, { status: 502 }),
      Response.json({ items: [charge] }),
    ]);
    renderPage();
    expect(await screen.findByText("JBL Charge 6")).toBeDefined();
    expect(fetchMock.mock.calls.filter(([url]) => url === "/vendor/api/finds")).toHaveLength(3);
  });

  it("says when there is nothing to buy", async () => {
    stubApi([Response.json({ items: [] })]);
    renderPage();
    expect(
      await screen.findByText(
        "Ahora no hay nada que valga la pena comprar. La búsqueda corre tres veces al día.",
      ),
    ).toBeDefined();
  });

  it("says when the list fails, and tries again on request", async () => {
    const fetchMock = stubApi([
      Response.json({ code: "error", message: "boom" }, { status: 500 }),
      Response.json({ items: [charge] }),
    ]);
    renderPage();

    const alert = await screen.findByRole("alert");
    expect(
      within(alert).getByText("No se pudo cargar la lista. Revisá tu conexión e intentalo de nuevo."),
    ).toBeDefined();
    // A 500 is not a server waking up, so it is not retried by itself.
    expect(fetchMock.mock.calls.filter(([url]) => url === "/vendor/api/finds")).toHaveLength(1);

    fireEvent.click(within(alert).getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByText("JBL Charge 6")).toBeDefined();
  });
});

describe("ComprarPage list", () => {
  it("shows each product in the API's order, with cost and profit", async () => {
    stubApi([Response.json({ items: [charge, phone] })]);
    renderPage();

    const rows = await screen.findAllByRole("button", { expanded: false });
    expect(rows.map((row) => row.textContent)).toEqual([
      expect.stringContaining("JBL Charge 6"),
      expect.stringContaining("Samsung Galaxy A57 128GB"),
    ]);
    expect(within(rows[0]!).getByText("Ganás $52.88")).toBeDefined();
    expect(within(rows[0]!).getByText("Cuesta $107.40 · 2 precios locales")).toBeDefined();
    expect(within(rows[1]!).getByText("Cuesta $235.00 · 1 precio local")).toBeDefined();
  });

  it("draws the profit solid with two local prices and striped with one", async () => {
    stubApi([Response.json({ items: [charge, phone] })]);
    renderPage();
    await screen.findByText("JBL Charge 6");
    const bars = screen.getAllByTestId("profit-bar");
    expect(bars.map((bar) => bar.dataset.striped)).toEqual(["false", "true"]);
  });

  it("opens the prices and costs under the product", async () => {
    stubApi([Response.json({ items: [charge] })]);
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /JBL Charge 6/ }));

    expect(screen.getByRole("button", { name: /JBL Charge 6/, expanded: true })).toBeDefined();
    expect(screen.getByText("$99.00")).toBeDefined();
    // 14:05 UTC is 8:05 in Managua.
    expect(screen.getByText("Leído el 17 dic 2026, 8:05 a. m.")).toBeDefined();
    expect(screen.getByText(/\$8\.40 por 1\.20 lb/)).toBeDefined();
    expect(screen.getByText("Peso estimado, revisalo en Amazon")).toBeDefined();
    expect(screen.getByText("$119.82")).toBeDefined();
    expect(screen.getByText("C$5,980.00")).toBeDefined();
    expect(screen.getByText("Siman: C$6,500.00")).toBeDefined();
    expect(screen.getByText("· 16 dic 2026")).toBeDefined();
    expect(screen.getByRole("link", { name: "Ver en Siman" }).getAttribute("href")).toBe(
      "https://www.siman.com/ni/jbl-charge-6",
    );
    expect(screen.getByRole("link", { name: "Ver la oferta" }).getAttribute("href")).toBe(
      "https://www.dealnews.com/jbl-charge-6",
    );
  });

  it("shows the flat phone fee, and no link that is not https", async () => {
    stubApi([Response.json({ items: [phone] })]);
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /Galaxy/ }));

    expect(screen.getByText(/tarifa fija de teléfono/)).toBeDefined();
    expect(screen.queryByText("Peso estimado, revisalo en Amazon")).toBeNull();
    expect(screen.getByText("Walmart: C$12,000.00")).toBeDefined();
    expect(screen.queryByRole("link", { name: "Ver en Walmart" })).toBeNull();
  });

  it("shows a price a seller typed, in Spanish and without a link", async () => {
    const typed = {
      source: "other_shop",
      price_nio: "6400.00",
      seen_on: "2026-12-17",
      url: null,
      shop_item_id: null,
      typed_price_id: 7,
      mine: false,
    };
    stubApi([Response.json({ items: [{ ...charge, prices: [typed, ...charge.prices] }] })]);
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /JBL Charge 6/ }));

    expect(screen.getByText("Otra tienda: C$6,400.00")).toBeDefined();
    expect(screen.queryByRole("link", { name: /other_shop|Otra tienda/ })).toBeNull();
    expect(screen.getAllByRole("link", { name: /^Ver en / })).toHaveLength(2);
  });

  it("does not mark a weight a seller typed as estimated", async () => {
    stubApi([Response.json({ items: [{ ...charge, weight_source: "seller" }] })]);
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /JBL Charge 6/ }));
    expect(screen.queryByText("Peso estimado, revisalo en Amazon")).toBeNull();
  });
});

describe("ComprarPage sites", () => {
  it("names a site that failed and its last good read", async () => {
    stubApi(
      [Response.json({ items: [charge] })],
      [
        Response.json({
          sites: [
            ...allGood.sites,
            {
              site: "Siman",
              last_run: {
                started: "2026-12-17T14:00:00Z",
                ended: "2026-12-17T14:01:00Z",
                ok: false,
                count: 0,
                message: "Siman answered 500",
              },
              last_good_read: "2026-12-16T20:30:00Z",
            },
            {
              site: "Walmart",
              last_run: {
                started: "2026-12-17T14:00:00Z",
                ended: "2026-12-17T14:01:00Z",
                ok: false,
                count: 0,
                message: "zero products",
              },
              last_good_read: null,
            },
          ],
        } satisfies Sources),
      ],
    );
    renderPage();

    expect(
      await screen.findByText(
        "No se pudo leer Siman. Últimos precios buenos: 16 dic 2026, 2:30 p. m.",
      ),
    ).toBeDefined();
    expect(
      screen.getByText("No se pudo leer Walmart, y todavía no hay precios buenos de ese sitio."),
    ).toBeDefined();
    expect(screen.queryByText(/DealNews/)).toBeNull();
  });

  it("says nothing about sites when they all worked", async () => {
    stubApi([Response.json({ items: [charge] })]);
    renderPage();
    await screen.findByText("JBL Charge 6");
    expect(screen.queryByText(/No se pudo leer/)).toBeNull();
  });
});
