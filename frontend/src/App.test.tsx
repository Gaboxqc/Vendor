import { QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Me } from "./api/client";
import { App } from "./App";
import { makeQueryClient } from "./queryClient";

const ana: Me = { username: "ana", is_admin: false, money_usd: "100.00" };
const loggedOut = () =>
  Response.json({ code: "not_logged_in", message: "Log in first." }, { status: 401 });
const wrongLogin = () =>
  Response.json(
    { code: "wrong_login", message: "The username or the password is wrong." },
    { status: 401 },
  );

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

const empty: Record<string, Route> = {
  "GET /vendor/api/finds": () => Response.json({ items: [] }),
  "GET /vendor/api/sources": () => Response.json({ sites: [] }),
};

function renderApp() {
  render(
    <QueryClientProvider client={makeQueryClient()}>
      <App retryDelayMs={1} />
    </QueryClientProvider>,
  );
}

async function typeLogin(username: string, password: string) {
  // The home page comes first; its Entrar opens the login screen.
  fireEvent.click(await screen.findByRole("button", { name: "Entrar" }));
  fireEvent.change(await screen.findByLabelText("Usuario"), { target: { value: username } });
  fireEvent.change(screen.getByLabelText("Contraseña"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("App", () => {
  it("shows the home page with no session, and Entrar opens the login screen", async () => {
    stubApi({ "GET /vendor/api/me": loggedOut });
    renderApp();
    expect(
      await screen.findByRole("heading", {
        name: "Comprá en Amazon solo lo que deja ganancia en Nicaragua.",
      }),
    ).toBeDefined();
    expect(screen.queryByRole("button", { name: "Salir" })).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByLabelText("Usuario")).toBeDefined();
    fireEvent.click(screen.getByRole("button", { name: "Volver al inicio" }));
    expect(await screen.findAllByRole("button", { name: "Entrar a Vendor" })).toHaveLength(2);
  });

  it("opens Comprar with a live session", async () => {
    stubApi({ ...empty, "GET /vendor/api/me": () => Response.json(ana) });
    renderApp();
    expect(await screen.findByRole("heading", { name: "Comprar" })).toBeDefined();
    expect(screen.getByText("ana")).toBeDefined();
  });

  it("logs in and opens Comprar", async () => {
    const fetchMock = stubApi({
      ...empty,
      "GET /vendor/api/me": loggedOut,
      "POST /vendor/api/login": () => Response.json(ana),
    });
    renderApp();
    await typeLogin("Ana", "a good password");

    expect(await screen.findByRole("heading", { name: "Comprar" })).toBeDefined();
    const login = fetchMock.mock.calls.find(([, init]) => init?.method === "POST");
    expect(JSON.parse(String(login?.[1]?.body))).toEqual({
      username: "Ana",
      password: "a good password",
    });
  });

  it("says the same thing for a wrong login and a locked account, and clears the password", async () => {
    stubApi({ "GET /vendor/api/me": loggedOut, "POST /vendor/api/login": wrongLogin });
    renderApp();
    await typeLogin("ana", "wrong password");

    expect((await screen.findByRole("alert")).textContent).toBe(
      "El usuario o la contraseña no son correctos. Después de 10 intentos fallidos, la cuenta se bloquea 15 minutos.",
    );
    expect((screen.getByLabelText("Contraseña") as HTMLInputElement).value).toBe("");
    expect((screen.getByLabelText("Usuario") as HTMLInputElement).value).toBe("ana");
  });

  it("says when the server cannot be reached while logging in", async () => {
    stubApi({
      "GET /vendor/api/me": loggedOut,
      "POST /vendor/api/login": () => {
        throw new TypeError("Failed to fetch");
      },
    });
    renderApp();
    await typeLogin("ana", "a good password");
    expect((await screen.findByRole("alert")).textContent).toBe(
      "No se pudo contactar el servidor. Revisá tu conexión e intentalo de nuevo.",
    );
  });

  it("logs out with Salir", async () => {
    const fetchMock = stubApi({
      ...empty,
      "GET /vendor/api/me": () => Response.json(ana),
      "POST /vendor/api/logout": () => new Response(null, { status: 204 }),
    });
    renderApp();
    fireEvent.click(await screen.findByRole("button", { name: "Salir" }));

    expect(await screen.findByRole("button", { name: "Entrar" })).toBeDefined();
    expect(fetchMock.mock.calls.some(([url]) => url === "/vendor/api/logout")).toBe(true);
  });

  it("goes back to the home page when the session ends", async () => {
    stubApi({ ...empty, "GET /vendor/api/me": () => Response.json(ana), "GET /vendor/api/finds": loggedOut });
    renderApp();
    expect(await screen.findByRole("button", { name: "Entrar" })).toBeDefined();
  });

  it("lowering the money to $50 removes what costs more from Comprar", async () => {
    let money = "100.00";
    const find = (product_id: number, name: string, amazon_usd: string) => ({
      product_id,
      name,
      amazon_usd,
      shipping_usd: "8.40",
      weight_lb: "1.20",
      weight_source: "seller",
      max_usd: "119.82",
      sell_nio: "5980.00",
      profit_usd: "20.00",
      deal_url: "https://www.dealnews.com/x",
      deal_seen_at: "2026-12-17T14:05:00Z",
      prices: [],
    });
    const all = [find(1, "JBL Charge 6", "90.00"), find(2, "Anker Soundcore", "40.00")];
    stubApi({
      ...empty,
      "GET /vendor/api/me": () => Response.json({ ...ana, money_usd: money }),
      // Like the API: Amazon price plus shipping at most the money.
      "GET /vendor/api/finds": () =>
        Response.json({
          items: all.filter((f) => Number(f.amazon_usd) + Number(f.shipping_usd) <= Number(money)),
        }),
      "PATCH /vendor/api/me": (init) => {
        money = (JSON.parse(String(init?.body)) as { money_usd: string }).money_usd;
        money = Number(money).toFixed(2);
        return Response.json({ ...ana, money_usd: money });
      },
    });
    renderApp();
    expect(await screen.findByText("JBL Charge 6")).toBeDefined();

    fireEvent.click(screen.getByRole("button", { name: "Cuenta" }));
    fireEvent.change(await screen.findByLabelText("Dólares"), { target: { value: "50" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));
    expect(await screen.findByText("Guardado. Comprar ya usa $50.00.")).toBeDefined();
    fireEvent.click(screen.getByRole("button", { name: "Comprar" }));

    expect(await screen.findByText("Anker Soundcore")).toBeDefined();
    expect(screen.queryByText("JBL Charge 6")).toBeNull();
    expect(screen.getByText(/Solo lo que cuesta \$50\.00 o menos/)).toBeDefined();
  });

  it("marks the screen that is open", async () => {
    stubApi({ ...empty, "GET /vendor/api/me": () => Response.json(ana) });
    renderApp();
    const comprar = await screen.findByRole("button", { name: "Comprar" });
    expect(comprar.getAttribute("aria-current")).toBe("page");

    fireEvent.click(screen.getByRole("button", { name: "Cuenta" }));

    expect(await screen.findByRole("heading", { name: "Cuenta" })).toBeDefined();
    expect(screen.getByRole("button", { name: "Cuenta" }).getAttribute("aria-current")).toBe("page");
    expect(comprar.getAttribute("aria-current")).toBeNull();
  });

  it("opens Precios for every seller", async () => {
    stubApi({
      ...empty,
      "GET /vendor/api/me": () => Response.json(ana),
      "GET /vendor/api/price-checks": () => Response.json({ items: [] }),
    });
    renderApp();

    fireEvent.click(await screen.findByRole("button", { name: "Precios" }));

    expect(await screen.findByRole("heading", { name: "Precios" })).toBeDefined();
    expect(await screen.findByText(/Ahora no hace falta ningún precio/)).toBeDefined();
  });

  it("shows Administrar only to the admin", async () => {
    stubApi({ ...empty, "GET /vendor/api/me": () => Response.json(ana) });
    renderApp();
    expect(await screen.findByRole("button", { name: "Cuenta" })).toBeDefined();
    expect(screen.queryByRole("button", { name: "Administrar" })).toBeNull();
  });

  it("opens Administrar for the admin", async () => {
    const gabriel: Me = { username: "Gabriel", is_admin: true, money_usd: "100.00" };
    stubApi({
      ...empty,
      "GET /vendor/api/me": () => Response.json(gabriel),
      "GET /vendor/api/accounts": () =>
        Response.json({
          items: [{ id: 1, username: "Gabriel", is_admin: true, disabled: false }],
        }),
      "GET /vendor/api/settings": () =>
        Response.json({
          shipping_per_lb_usd: "7.00",
          phone_shipping_usd: "35.00",
          profit_percent: "25.00",
          min_profit_usd: "15.00",
          under_cheapest_percent: "8.00",
          sale_cost_usd: "3.00",
          nio_per_usd: "36.6243",
        }),
    });
    renderApp();
    fireEvent.click(await screen.findByRole("button", { name: "Administrar" }));

    expect(await screen.findByRole("heading", { name: "Administrar" })).toBeDefined();
    expect(await screen.findByText("Vos, administrador")).toBeDefined();
    expect(await screen.findByDisplayValue("36.6243")).toBeDefined();
  });

  it("waits for a sleeping server before asking for a login", async () => {
    let calls = 0;
    stubApi({
      "GET /vendor/api/me": () => (++calls < 3 ? new Response("waking", { status: 503 }) : loggedOut()),
    });
    renderApp();
    expect(await screen.findByRole("button", { name: "Entrar" })).toBeDefined();
    expect(calls).toBe(3);
  });
});
