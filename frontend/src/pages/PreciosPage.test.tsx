import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Added, PriceCheck } from "../api/client";
import { PreciosPage } from "./PreciosPage";

const charge: PriceCheck = {
  product_id: 12,
  name: "JBL Charge 6",
  amazon_usd: "99.00",
  shipping_usd: "8.40",
  weight_lb: "1.20",
  weight_source: "seller",
  needed_nio: "5049.32",
  deal_url: "https://www.dealnews.com/jbl-charge-6",
  search_url: "https://www.facebook.com/marketplace/search/?query=JBL%20Charge%206",
};

const buy: Added = {
  price: {
    source: "marketplace",
    price_nio: "6500.00",
    seen_on: "2026-12-17",
    url: null,
    shop_item_id: null,
    typed_price_id: 7,
    mine: true,
  },
  answer: {
    verdict: "buy",
    shipping_usd: "8.40",
    max_usd: "119.82",
    sell_nio: "5980.00",
    profit_usd: "52.88",
  },
};

const tooLow = () =>
  Response.json({ code: "price_looks_low", message: "Under 60%." }, { status: 409 });

type Route = (init: RequestInit | undefined) => Response | Promise<Response>;

/** A fake API: one handler per "METHOD /path". Unknown requests fail the test. */
function stubApi(routes: Record<string, Route>) {
  const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    const key = `${init?.method ?? "GET"} ${String(input)}`;
    const route = routes[key];
    if (!route) throw new Error(`unexpected request ${key}`);
    return route(init);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function sent(fetchMock: ReturnType<typeof stubApi>, key: string): unknown[] {
  return fetchMock.mock.calls
    .filter(([input, init]) => `${init?.method ?? "GET"} ${String(input)}` === key)
    .map(([, init]) => JSON.parse(String(init?.body)));
}

const listed = () => Response.json({ items: [charge] });
const POST = "POST /vendor/api/products/12/prices";

function renderPage() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <PreciosPage retryDelayMs={1} />
    </QueryClientProvider>,
  );
}

async function typePrice(price: string, where = "marketplace") {
  fireEvent.change(await screen.findByLabelText("Precio en córdobas"), {
    target: { value: price },
  });
  fireEvent.change(screen.getByLabelText("Dónde lo viste"), { target: { value: where } });
  fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("PreciosPage list", () => {
  it("shows each product with the price needed and its links", async () => {
    stubApi({ "GET /vendor/api/price-checks": listed });
    renderPage();

    expect(await screen.findByRole("heading", { name: "JBL Charge 6" })).toBeDefined();
    expect(screen.getByText("Amazon $99.00 · envío $8.40")).toBeDefined();
    expect(screen.getByText("C$5,049.32")).toBeDefined();
    expect(screen.getByRole("link", { name: "Buscar en Marketplace" }).getAttribute("href")).toBe(
      charge.search_url,
    );
    expect(screen.getByRole("link", { name: "Ver la oferta" }).getAttribute("href")).toBe(
      charge.deal_url,
    );
    expect(screen.getByText("Solo precios de productos nuevos.")).toBeDefined();
  });

  it("says when no price is needed", async () => {
    stubApi({ "GET /vendor/api/price-checks": () => Response.json({ items: [] }) });
    renderPage();
    expect(await screen.findByText(/Ahora no hace falta ningún precio/)).toBeDefined();
  });

  it("says when the list fails, and tries again on request", async () => {
    let answer: Route = () => Response.json({ code: "error", message: "x" }, { status: 500 });
    stubApi({ "GET /vendor/api/price-checks": (init) => answer(init) });
    renderPage();

    expect(await screen.findByText(/No se pudo cargar la lista/)).toBeDefined();
    answer = listed;
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByRole("heading", { name: "JBL Charge 6" })).toBeDefined();
  });

  it("keeps asking while the server wakes up", async () => {
    let calls = 0;
    stubApi({
      "GET /vendor/api/price-checks": () =>
        ++calls < 3 ? new Response("", { status: 503 }) : listed(),
    });
    renderPage();
    expect(await screen.findByRole("heading", { name: "JBL Charge 6" })).toBeDefined();
  });
});

describe("PreciosPage weights", () => {
  it("asks for a missing weight, then shows the price needed", async () => {
    const tv: PriceCheck = {
      ...charge,
      product_id: 30,
      name: "LG OLED TV",
      shipping_usd: null,
      weight_lb: null,
      weight_source: null,
      needed_nio: null,
    };
    let weighed = false;
    const fetchMock = stubApi({
      "GET /vendor/api/price-checks": () =>
        Response.json({
          items: [weighed ? { ...tv, shipping_usd: "315.00", weight_lb: "45.00",
                              weight_source: "seller", needed_nio: "30000.00" } : tv],
        }),
      "PATCH /vendor/api/products/30": () => {
        weighed = true;
        return Response.json({ product_id: 30, weight_lb: "45.00", weight_source: "seller" });
      },
    });
    renderPage();

    expect(await screen.findByText(/Falta el peso/)).toBeDefined();
    expect(screen.queryByLabelText("Precio en córdobas")).toBeNull();
    fireEvent.change(screen.getByLabelText("Peso en libras, de la página de Amazon"), {
      target: { value: "45" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar peso" }));

    expect(await screen.findByText("C$30,000.00")).toBeDefined();
    expect(screen.getByLabelText("Precio en córdobas")).toBeDefined();
    expect(sent(fetchMock, "PATCH /vendor/api/products/30")).toEqual([{ weight_lb: "45" }]);
  });
});

describe("PreciosPage typing a price", () => {
  it("shows the answer without reloading the page", async () => {
    const fetchMock = stubApi({
      "GET /vendor/api/price-checks": listed,
      [POST]: () => Response.json(buy, { status: 201 }),
    });
    renderPage();

    await typePrice("C$ 6500", "encuentra24");

    const answer = await screen.findByText(/Conviene comprarlo/);
    expect(answer.textContent).toBe("Conviene comprarlo. Ganancia $52.88 si cuesta $119.82 o menos en Amazon.");
    expect(within(answer).getByText("$52.88").className).toContain("text-earned");
    expect(screen.getByText(/Guardaste C\$6,500\.00/)).toBeDefined();
    expect(sent(fetchMock, POST)).toEqual([
      { price_nio: "6500", where: "encuentra24", confirm: false },
    ]);
    // Only one load of the list: the answer came from the POST.
    expect(fetchMock.mock.calls.filter(([input]) => String(input).endsWith("price-checks"))).toHaveLength(1);
  });

  it("says when the price does not make it worth buying", async () => {
    stubApi({
      "GET /vendor/api/price-checks": listed,
      [POST]: () =>
        Response.json(
          { ...buy, answer: { ...buy.answer, verdict: "skip", max_usd: "80.10", profit_usd: "-10.00" } },
          { status: 201 },
        ),
    });
    renderPage();
    await typePrice("4000");
    expect(
      await screen.findByText(/No conviene: con ese precio, solo conviene si cuesta \$80\.10/),
    ).toBeDefined();
  });

  it("says plainly when a price leaves no profit at any Amazon price", async () => {
    stubApi({
      "GET /vendor/api/price-checks": listed,
      [POST]: () =>
        Response.json(
          { ...buy, answer: { ...buy.answer, verdict: "skip", max_usd: "-4.20", profit_usd: "-90.00" } },
          { status: 201 },
        ),
    });
    renderPage();
    await typePrice("900");
    expect(await screen.findByText("No conviene: con ese precio no deja ganancia.")).toBeDefined();
  });

  it("asks for confirmation when the price looks too low, and sends it on yes", async () => {
    const fetchMock = stubApi({
      "GET /vendor/api/price-checks": listed,
      [POST]: (init) =>
        JSON.parse(String(init?.body)).confirm
          ? Response.json(buy, { status: 201 })
          : tooLow(),
    });
    renderPage();

    await typePrice("650");

    expect(await screen.findByText(/¿Seguro\? Es menos del 60% del precio en Amazon/)).toBeDefined();
    expect(screen.queryByText(/Conviene comprarlo/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Sí, guardar" }));
    expect(await screen.findByText(/Conviene comprarlo/)).toBeDefined();
    expect(sent(fetchMock, POST)).toEqual([
      { price_nio: "650", where: "marketplace", confirm: false },
      { price_nio: "650", where: "marketplace", confirm: true },
    ]);
  });

  it("lets the seller correct a price that looks too low", async () => {
    const fetchMock = stubApi({ "GET /vendor/api/price-checks": listed, [POST]: tooLow });
    renderPage();

    await typePrice("650");
    fireEvent.click(await screen.findByRole("button", { name: "Corregir" }));

    await waitFor(() => expect(screen.queryByText(/¿Seguro\?/)).toBeNull());
    expect(screen.getByRole("button", { name: "Guardar" })).toBeDefined();
    expect(sent(fetchMock, POST)).toHaveLength(1);
  });

  it("asks for the price without commas and sends nothing", async () => {
    const fetchMock = stubApi({ "GET /vendor/api/price-checks": listed });
    renderPage();

    await typePrice("6,500");

    expect(screen.getByText("Escribe el precio sin comas, por ejemplo 6500.")).toBeDefined();
    expect(sent(fetchMock, POST)).toHaveLength(0);
  });

  it("explains a price the server refuses", async () => {
    stubApi({
      "GET /vendor/api/price-checks": listed,
      [POST]: () =>
        Response.json({ code: "price_looks_wrong", message: "x" }, { status: 422 }),
    });
    renderPage();
    await typePrice("abc");
    expect(await screen.findByText(/Escribe el precio en córdobas/)).toBeDefined();
  });

  it("undoes a price just typed", async () => {
    const fetchMock = stubApi({
      "GET /vendor/api/price-checks": listed,
      [POST]: () => Response.json(buy, { status: 201 }),
      "DELETE /vendor/api/prices/7": () => new Response(null, { status: 204 }),
    });
    renderPage();
    await typePrice("6500");

    fireEvent.click(await screen.findByRole("button", { name: "Deshacer" }));

    expect(await screen.findByRole("button", { name: "Guardar" })).toBeDefined();
    expect(screen.queryByText(/Conviene comprarlo/)).toBeNull();
    expect(
      fetchMock.mock.calls.some(([input, init]) => init?.method === "DELETE" && String(input).endsWith("/prices/7")),
    ).toBe(true);
  });
});
