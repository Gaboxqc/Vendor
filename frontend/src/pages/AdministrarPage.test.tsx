import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { AccountRow, Me, SharedSettings } from "../api/client";
import { AdministrarPage } from "./AdministrarPage";

const gabriel: Me = { username: "Gabriel", is_admin: true, money_usd: "100.00" };
const admin: AccountRow = { id: 1, username: "Gabriel", is_admin: true, disabled: false };
const ana: AccountRow = { id: 2, username: "Ana", is_admin: false, disabled: false };
const settings: SharedSettings = {
  shipping_per_lb_usd: "7.00",
  phone_shipping_usd: "35.00",
  profit_percent: "25.00",
  min_profit_usd: "15.00",
  under_cheapest_percent: "8.00",
  sale_cost_usd: "3.00",
  nio_per_usd: "36.6243",
};

type Route = (body: unknown) => Response;

/** A fake API: one handler per "METHOD /path". Returns what each request sent. */
function stubApi(routes: Record<string, Route>) {
  const sent: { key: string; body: unknown }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(async (input, init) => {
      const key = `${init?.method ?? "GET"} ${String(input)}`;
      const route = routes[key];
      if (!route) throw new Error(`unexpected request ${key}`);
      const body: unknown = init?.body ? JSON.parse(String(init.body)) : undefined;
      sent.push({ key, body });
      return route(body);
    }),
  );
  return sent;
}

const reads: Record<string, Route> = {
  "GET /vendor/api/accounts": () => Response.json({ items: [ana, admin] }),
  "GET /vendor/api/settings": () => Response.json(settings),
};

function renderPage() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <AdministrarPage me={gabriel} />
    </QueryClientProvider>,
  );
}

async function line(username: string) {
  return (await screen.findByText(username)).closest("li") as HTMLElement;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("AdministrarPage", () => {
  it("lists the accounts and offers no buttons on the admin's own", async () => {
    stubApi(reads);
    renderPage();

    const own = await line("Gabriel");
    expect(within(own).getByText("Vos, administrador")).toBeDefined();
    expect(within(own).queryByRole("button")).toBeNull();
    const seller = await line("Ana");
    expect(within(seller).getByRole("button", { name: "Desactivar" })).toBeDefined();
  });

  it("disables an account and shows it as disabled", async () => {
    const sent = stubApi({
      ...reads,
      "PATCH /vendor/api/accounts/2": () => Response.json({ ...ana, disabled: true }),
    });
    renderPage();
    fireEvent.click(within(await line("Ana")).getByRole("button", { name: "Desactivar" }));

    expect(await within(await line("Ana")).findByRole("button", { name: "Activar" })).toBeDefined();
    expect(within(await line("Ana")).getByText("Desactivada")).toBeDefined();
    expect(sent.at(-1)).toEqual({ key: "PATCH /vendor/api/accounts/2", body: { disabled: true } });
  });

  it("gives a new password", async () => {
    const sent = stubApi({
      ...reads,
      "PATCH /vendor/api/accounts/2": () => Response.json(ana),
    });
    renderPage();
    fireEvent.click(within(await line("Ana")).getByRole("button", { name: "Nueva contraseña" }));
    fireEvent.change(screen.getByLabelText("Contraseña nueva para Ana"), {
      target: { value: "nueva-clave-1" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar contraseña" }));

    expect(await screen.findByText(/Contraseña cambiada\. Dásela a Ana/)).toBeDefined();
    expect(sent.at(-1)?.body).toEqual({ password: "nueva-clave-1" });
  });

  it("creates an account and asks for the list again", async () => {
    let created = false;
    const luis: AccountRow = { id: 3, username: "Luis", is_admin: false, disabled: false };
    stubApi({
      ...reads,
      "GET /vendor/api/accounts": () =>
        Response.json({ items: created ? [ana, admin, luis] : [ana, admin] }),
      "POST /vendor/api/accounts": () => {
        created = true;
        return Response.json(luis, { status: 201 });
      },
    });
    renderPage();
    fireEvent.change(await screen.findByLabelText("Nombre de usuario"), {
      target: { value: "Luis" },
    });
    fireEvent.change(screen.getByLabelText("Primera contraseña"), {
      target: { value: "primera-clave" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect(await screen.findByText("Cuenta creada para Luis. Dale su contraseña.")).toBeDefined();
    expect(await line("Luis")).toBeDefined();
    expect((screen.getByLabelText("Nombre de usuario") as HTMLInputElement).value).toBe("");
  });

  it("says in Spanish when the name is taken", async () => {
    stubApi({
      ...reads,
      "POST /vendor/api/accounts": () =>
        Response.json({ code: "username_taken", message: "..." }, { status: 409 }),
    });
    renderPage();
    fireEvent.change(await screen.findByLabelText("Nombre de usuario"), {
      target: { value: "ana" },
    });
    fireEvent.change(screen.getByLabelText("Primera contraseña"), {
      target: { value: "primera-clave" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Crear cuenta" }));

    expect((await screen.findByRole("alert")).textContent).toBe(
      "Ya existe una cuenta con ese nombre.",
    );
  });

  it("shows the settings with percentages and sends only what changed", async () => {
    const sent = stubApi({
      ...reads,
      "PATCH /vendor/api/settings": () =>
        Response.json({ ...settings, shipping_per_lb_usd: "8.00" }),
    });
    renderPage();
    const perPound = await screen.findByLabelText("Envío por libra (US$)");
    expect((screen.getByLabelText("Ganancia buscada (% de lo gastado)") as HTMLInputElement).value).toBe(
      "25.00",
    );
    const save = screen.getByRole("button", { name: "Guardar ajustes" }) as HTMLButtonElement;
    expect(save.disabled).toBe(true);

    fireEvent.change(perPound, { target: { value: " 8 " } });
    fireEvent.click(save);

    expect(
      await screen.findByText("Guardado. Comprar ya usa estos números para todos."),
    ).toBeDefined();
    expect(sent.at(-1)).toEqual({
      key: "PATCH /vendor/api/settings",
      body: { shipping_per_lb_usd: "8" },
    });
    expect((perPound as HTMLInputElement).value).toBe("8.00");
  });

  it("says in Spanish when a setting looks wrong", async () => {
    stubApi({
      ...reads,
      "PATCH /vendor/api/settings": () =>
        Response.json({ code: "setting_looks_wrong", message: "..." }, { status: 422 }),
    });
    renderPage();
    fireEvent.change(await screen.findByLabelText("Tipo de cambio (C$ por dólar)"), {
      target: { value: "0" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Guardar ajustes" }));

    expect((await screen.findByRole("alert")).textContent).toBe(
      "Algún número no es válido. Usá punto para los decimales y no lo dejés vacío.",
    );
  });
});
