import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { todayInManagua } from "../format";
import { PurchaseForm } from "./PurchaseForm";

type Route = (init: RequestInit | undefined) => Response | Promise<Response>;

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

function renderForm() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <PurchaseForm productId={12} amazonUsd="99.00" />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("PurchaseForm", () => {
  it("records a purchase with the Amazon price and today to start", async () => {
    const fetchMock = stubApi({
      "POST /vendor/api/purchases": () => Response.json({}, { status: 201 }),
    });
    renderForm();
    expect((screen.getByLabelText(/Precio pagado/) as HTMLInputElement).value).toBe("99.00");

    fireEvent.change(screen.getByLabelText("Cantidad"), { target: { value: "2" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar compra" }));

    expect(await screen.findByText("Guardado en Mis compras.")).toBeDefined();
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({
      product_id: 12,
      quantity: 2,
      paid_usd: "99.00",
      bought_on: todayInManagua(),
    });
  });

  it("explains a product that needs its weight", async () => {
    stubApi({
      "POST /vendor/api/purchases": () =>
        Response.json({ code: "weight_needed", message: "x" }, { status: 409 }),
    });
    renderForm();
    fireEvent.click(screen.getByRole("button", { name: "Guardar compra" }));

    expect(await screen.findByText(/necesita su peso/)).toBeDefined();
  });
});
