import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Purchase } from "../api/client";
import { todayInManagua } from "../format";
import { MisComprasPage } from "./MisComprasPage";

/** Two speakers bought at $99, one sold for C$6,000: the numbers of the API's own test. */
const charge: Purchase = {
  purchase_id: 1,
  product_id: 12,
  name: "JBL Charge 6",
  quantity: 2,
  paid_usd: "99.00",
  shipping_usd: "8.40",
  expected_profit_usd: "52.88",
  bought_on: "2026-12-10",
  sold: 1,
  real_profit_usd: "53.43",
  sales: [
    {
      sale_id: 5,
      price_nio: "6000.00",
      nio_per_usd: "36.6243",
      sale_cost_usd: "3.00",
      sold_on: "2026-12-16",
      profit_usd: "53.43",
    },
  ],
};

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

function renderPage() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MisComprasPage retryDelayMs={1} />
    </QueryClientProvider>,
  );
}

async function openPurchase(name = "JBL Charge 6") {
  fireEvent.click(await screen.findByRole("button", { name: new RegExp(name) }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("MisComprasPage", () => {
  it("shows a purchase and its sale with real profit next to the expected one", async () => {
    stubApi({ "GET /vendor/api/purchases": () => Response.json({ items: [charge] }) });
    renderPage();

    const row = await screen.findByRole("button", { name: /JBL Charge 6/ });
    expect(within(row).getByText("Ganas $53.43").className).toContain("text-earned");
    expect(within(row).getByText(/10 dic 2026 · vendidas 1 de 2 · cuesta \$107.40 c\/u/)).toBeDefined();

    await openPurchase();
    const details = document.querySelector("dl");
    expect(details).not.toBeNull();
    const terms = within(details as HTMLElement);
    expect(terms.getByText("Ganancia esperada").nextSibling?.textContent).toBe("$52.88 c/u");
    expect(terms.getByText("Esperada por 1 unidad vendida").nextSibling?.textContent).toBe(
      "$52.88",
    );
    expect(terms.getByText("Ganancia real").nextSibling?.textContent).toBe("$53.43");
    expect(screen.getByText("16 dic 2026 · C$6,000.00")).toBeDefined();
  });

  it("shows a loss in plain words, not in yellow", async () => {
    const lost: Purchase = {
      ...charge,
      real_profit_usd: "-28.49",
      sales: [{ ...charge.sales[0]!, price_nio: "3000.00", profit_usd: "-28.49" }],
    };
    stubApi({ "GET /vendor/api/purchases": () => Response.json({ items: [lost] }) });
    renderPage();

    const row = await screen.findByRole("button", { name: /JBL Charge 6/ });
    expect(within(row).getByText("Pérdida de $28.49").className).not.toContain("text-earned");
  });

  it("records a sale and shows the purchase again", async () => {
    let items: Purchase[] = [{ ...charge, sold: 0, real_profit_usd: "0.00", sales: [] }];
    const fetchMock = stubApi({
      "GET /vendor/api/purchases": () => Response.json({ items }),
      "POST /vendor/api/purchases/1/sales": () => {
        items = [charge];
        return Response.json(charge, { status: 201 });
      },
    });
    renderPage();
    await openPurchase();

    fireEvent.change(screen.getByLabelText("Precio de venta en córdobas"), {
      target: { value: "6000" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar venta" }));

    expect(await screen.findByText("16 dic 2026 · C$6,000.00")).toBeDefined();
    const posted = fetchMock.mock.calls.find(([, init]) => init?.method === "POST");
    expect(JSON.parse(String(posted?.[1]?.body))).toEqual({
      price_nio: "6000",
      sold_on: todayInManagua(),
    });
  });

  it("explains a sale the server refuses", async () => {
    stubApi({
      "GET /vendor/api/purchases": () => Response.json({ items: [charge] }),
      "POST /vendor/api/purchases/1/sales": () =>
        Response.json({ code: "all_sold", message: "x" }, { status: 409 }),
    });
    renderPage();
    await openPurchase();
    fireEvent.change(screen.getByLabelText("Precio de venta en córdobas"), {
      target: { value: "6000" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar venta" }));

    expect(await screen.findByText("Ya vendiste todas las unidades de esta compra.")).toBeDefined();
  });

  it("asks for a price without commas", async () => {
    stubApi({ "GET /vendor/api/purchases": () => Response.json({ items: [charge] }) });
    renderPage();
    await openPurchase();
    fireEvent.change(screen.getByLabelText("Precio de venta en córdobas"), {
      target: { value: "6,000" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar venta" }));

    expect(screen.getByRole("alert").textContent).toContain("sin comas");
  });

  it("offers no sale form once every unit is sold", async () => {
    const soldOut = { ...charge, quantity: 1 };
    stubApi({ "GET /vendor/api/purchases": () => Response.json({ items: [soldOut] }) });
    renderPage();
    await openPurchase();

    expect(screen.getByText("Todas vendidas.")).toBeDefined();
    expect(screen.queryByRole("button", { name: "Guardar venta" })).toBeNull();
  });

  it("deletes a sale", async () => {
    let items: Purchase[] = [charge];
    const fetchMock = stubApi({
      "GET /vendor/api/purchases": () => Response.json({ items }),
      "DELETE /vendor/api/sales/5": () => {
        items = [{ ...charge, sold: 0, real_profit_usd: "0.00", sales: [] }];
        return new Response(null, { status: 204 });
      },
    });
    renderPage();
    await openPurchase();

    fireEvent.click(screen.getByRole("button", { name: "Borrar venta" }));

    expect(await screen.findByText("Sin ventas")).toBeDefined();
    expect(fetchMock.mock.calls.some(([, init]) => init?.method === "DELETE")).toBe(true);
  });

  it("deletes a purchase only after asking", async () => {
    let items: Purchase[] = [charge];
    const fetchMock = stubApi({
      "GET /vendor/api/purchases": () => Response.json({ items }),
      "DELETE /vendor/api/purchases/1": () => {
        items = [];
        return new Response(null, { status: 204 });
      },
    });
    renderPage();
    await openPurchase();

    fireEvent.click(screen.getByRole("button", { name: "Borrar compra" }));
    expect(screen.getByRole("alert").textContent).toContain("¿Borrar esta compra y sus venta");
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(fetchMock.mock.calls.some(([, init]) => init?.method === "DELETE")).toBe(false);

    fireEvent.click(screen.getByRole("button", { name: "Borrar compra" }));
    fireEvent.click(screen.getByRole("button", { name: "Sí, borrar" }));

    expect(await screen.findByText(/Aún no tienes compras/)).toBeDefined();
  });

  it("says when the list fails, and tries again on request", async () => {
    let answer: Route = () => Response.json({ code: "error", message: "x" }, { status: 500 });
    stubApi({ "GET /vendor/api/purchases": (init) => answer(init) });
    renderPage();

    expect(await screen.findByText(/No se pudo cargar la lista/)).toBeDefined();
    answer = () => Response.json({ items: [charge] });
    fireEvent.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByRole("button", { name: /JBL Charge 6/ })).toBeDefined();
  });
});
