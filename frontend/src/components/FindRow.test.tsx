import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Find } from "../api/client";
import { FindRow } from "./FindRow";

const charge: Find = {
  product_id: 12,
  name: "JBL Charge 6",
  amazon_usd: "99.00",
  shipping_usd: "14.00",
  weight_lb: "2.00",
  weight_source: "estimate",
  max_usd: "113.92",
  sell_nio: "5980.00",
  profit_usd: "46.88",
  deal_url: "https://www.dealnews.com/jbl-charge-6",
  deal_seen_at: "2026-12-17T14:05:00Z",
  prices: [
    {
      source: "Siman",
      price_nio: "6500.00",
      seen_on: "2026-12-16",
      url: "https://www.siman.com/ni/jbl-charge-6",
      shop_item_id: 88,
      typed_price_id: null,
      mine: false,
    },
    {
      source: "marketplace",
      price_nio: "6900.00",
      seen_on: "2026-12-17",
      url: null,
      shop_item_id: null,
      typed_price_id: 7,
      mine: true,
    },
    {
      source: "encuentra24",
      price_nio: "7000.00",
      seen_on: "2026-12-17",
      url: null,
      shop_item_id: null,
      typed_price_id: 8,
      mine: false,
    },
  ],
};

type Route = (init: RequestInit | undefined) => Response | Promise<Response>;

const LISTING = "GET /vendor/api/products/12/listing";
const listingText = "JBL Charge 6\nNuevo, sellado.\nPrecio: C$5,980";

/**
 * A fake API: one handler per "METHOD /path". Unknown requests fail the test. Opening a product
 * loads its listing text, so that answers unless a test gives its own.
 */
function stubApi(routes: Record<string, Route>) {
  const all: Record<string, Route> = {
    [LISTING]: () => Response.json({ product_id: 12, text: listingText }),
    ...routes,
  };
  const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    const key = `${init?.method ?? "GET"} ${String(input)}`;
    const route = all[key];
    if (!route) throw new Error(`unexpected request ${key}`);
    return route(init);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** The requests made, leaving out the listing text that every opened product loads. */
function calls(fetchMock: ReturnType<typeof stubApi>): string[] {
  return fetchMock.mock.calls
    .map(([input, init]) => `${init?.method ?? "GET"} ${String(input)}`)
    .filter((call) => call !== LISTING);
}

/** The body sent with the first request of `method`. */
function sent(fetchMock: ReturnType<typeof stubApi>, method: string): unknown {
  const call = fetchMock.mock.calls.find(([, init]) => init?.method === method);
  return JSON.parse(String(call?.[1]?.body));
}

/** Opens the product's details. Returns the query client, to see what it was told to reload. */
function renderOpen(find: Find = charge) {
  const client = new QueryClient();
  const invalidate = vi.spyOn(client, "invalidateQueries");
  render(
    <QueryClientProvider client={client}>
      <ul>
        <FindRow find={find} />
      </ul>
    </QueryClientProvider>,
  );
  fireEvent.click(screen.getByRole("button", { name: /JBL Charge 6/ }));
  return invalidate;
}

const reloaded = (invalidate: ReturnType<typeof renderOpen>) =>
  invalidate.mock.calls.map(([filters]) => JSON.stringify(filters?.queryKey));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("FindRow fixing mistakes", () => {
  it("corrects the weight and reloads Comprar and Precios", async () => {
    const fetchMock = stubApi({
      "PATCH /vendor/api/products/12": () =>
        Response.json({ product_id: 12, weight_lb: "1.20", weight_source: "seller" }),
    });
    const invalidate = renderOpen();

    fireEvent.click(screen.getByRole("button", { name: "Corregir peso" }));
    const field = screen.getByLabelText("Peso en libras, de la página de Amazon");
    expect((field as HTMLInputElement).value).toBe(""); // an estimate is not offered as the weight
    fireEvent.change(field, { target: { value: "1.20 lb" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar peso" }));

    expect(await screen.findByRole("button", { name: "Corregir peso" })).toBeDefined();
    expect(sent(fetchMock, "PATCH")).toEqual({ weight_lb: "1.20" });
    expect(reloaded(invalidate)).toEqual(['["finds"]', '["price-checks"]']);
  });

  it("asks for the weight with a dot, and explains a weight the server refuses", async () => {
    const fetchMock = stubApi({
      "PATCH /vendor/api/products/12": () =>
        Response.json({ code: "weight_looks_wrong", message: "x" }, { status: 422 }),
    });
    renderOpen();
    fireEvent.click(screen.getByRole("button", { name: "Corregir peso" }));
    const field = screen.getByLabelText("Peso en libras, de la página de Amazon");

    fireEvent.change(field, { target: { value: "1,2" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar peso" }));
    expect(screen.getByText("Usá punto para los decimales, por ejemplo 1.20.")).toBeDefined();
    expect(calls(fetchMock)).toEqual([]);

    fireEvent.change(field, { target: { value: "900" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar peso" }));
    expect(await screen.findByText(/Escribí el peso en libras/)).toBeDefined();
  });

  it("offers no weight to correct for a phone's flat fee", () => {
    renderOpen({ ...charge, weight_lb: null, weight_source: null, shipping_usd: "35.00" });
    expect(screen.queryByRole("button", { name: "Corregir peso" })).toBeNull();
  });

  it("rejects a shop price only after asking", async () => {
    const fetchMock = stubApi({
      "POST /vendor/api/products/12/matches/88/reject": () =>
        Response.json({ product_id: 12, shop_item_id: 88, rejected: true }),
    });
    const invalidate = renderOpen();

    // Only the shop price can be marked as another product.
    expect(screen.getAllByRole("button", { name: "No es el mismo producto" })).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "No es el mismo producto" }));
    expect(screen.getByText(/Este precio deja de contar para todos y no vuelve/)).toBeDefined();
    expect(calls(fetchMock)).toEqual([]);

    fireEvent.click(screen.getByRole("button", { name: "Sí, no es el mismo" }));

    await vi.waitFor(() =>
      expect(calls(fetchMock)).toEqual(["POST /vendor/api/products/12/matches/88/reject"]),
    );
    await vi.waitFor(() => expect(reloaded(invalidate)).toContain('["finds"]'));
  });

  it("cancels a rejection", () => {
    const fetchMock = stubApi({});
    renderOpen();
    fireEvent.click(screen.getByRole("button", { name: "No es el mismo producto" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByText(/deja de contar/)).toBeNull();
    expect(calls(fetchMock)).toEqual([]);
  });

  it("deletes only the seller's own typed price", async () => {
    const fetchMock = stubApi({
      "DELETE /vendor/api/prices/7": () => new Response(null, { status: 204 }),
    });
    renderOpen();

    expect(screen.getByText("Marketplace: C$6,900.00")).toBeDefined();
    expect(screen.getByText("· tu precio")).toBeDefined();
    expect(screen.getAllByRole("button", { name: "Borrar mi precio" })).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: "Borrar mi precio" }));

    await vi.waitFor(() => expect(calls(fetchMock)).toEqual(["DELETE /vendor/api/prices/7"]));
  });
});

describe("FindRow own sale", () => {
  it("says the seller's last sale is their selling price, in solid yellow", () => {
    renderOpen({ ...charge, prices: [], own_sale: { price_nio: "7000.00", sold_on: "2026-12-16" } });

    expect(screen.getByText(/según tu última venta/)).toBeDefined();
    expect(screen.getByText(/Tu última venta: C\$7,000.00/)).toBeDefined();
    expect(screen.getByText("Para vos cuenta tu venta, no los precios locales.")).toBeDefined();
    expect(screen.queryByText("Precios locales")).toBeNull();
    expect(screen.getByTestId("profit-bar").dataset.striped).toBe("false");
  });
});

describe("FindRow listing text", () => {
  it("shows the text, lets the seller edit it and copies it as edited", async () => {
    stubApi({});
    const writeText = vi.fn<(text: string) => Promise<void>>(async () => {});
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    renderOpen();

    const field = (await screen.findByLabelText("Texto para Marketplace")) as HTMLTextAreaElement;
    expect(field.value).toBe(listingText);

    const edited = `${listingText}\nEntrega en Managua.`;
    fireEvent.change(field, { target: { value: edited } });
    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));

    expect(await screen.findByText("Copiado. Pegalo en Marketplace.")).toBeDefined();
    expect(writeText).toHaveBeenCalledWith(edited);
  });

  it("selects the text when the browser refuses the clipboard", async () => {
    stubApi({});
    vi.stubGlobal("navigator", {
      clipboard: { writeText: async () => Promise.reject(new Error("denied")) },
    });
    renderOpen();
    const field = (await screen.findByLabelText("Texto para Marketplace")) as HTMLTextAreaElement;

    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));

    expect(await screen.findByText(/No se pudo copiar/)).toBeDefined();
    expect(field.selectionEnd - field.selectionStart).toBe(listingText.length);
  });

  it("explains a product with no local price yet", async () => {
    stubApi({
      [LISTING]: () => Response.json({ code: "no_price", message: "x" }, { status: 404 }),
    });
    renderOpen();

    expect(await screen.findByText(/todavía no tiene precio local/)).toBeDefined();
    expect(screen.queryByRole("button", { name: "Copiar" })).toBeNull();
  });
});
