import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Me } from "../api/client";
import { CuentaPage } from "./CuentaPage";

const ana: Me = { username: "Ana", is_admin: false, money_usd: "100.00" };

/** The API answers every PATCH /me with `answer`. Returns the bodies sent. */
function stubPatch(answer: () => Response) {
  const sent: unknown[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(async (input, init) => {
      if (init?.method !== "PATCH" || String(input) !== "/vendor/api/me") {
        throw new Error(`unexpected request ${init?.method} ${String(input)}`);
      }
      sent.push(JSON.parse(String(init.body)));
      return answer();
    }),
  );
  return sent;
}

function renderCuenta() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <CuentaPage me={ana} />
    </QueryClientProvider>,
  );
}

function typePasswords(current: string, fresh: string, again: string) {
  fireEvent.change(screen.getByLabelText("Contraseña actual"), { target: { value: current } });
  fireEvent.change(screen.getByLabelText("Contraseña nueva"), { target: { value: fresh } });
  fireEvent.change(screen.getByLabelText("Repite la contraseña nueva"), {
    target: { value: again },
  });
  fireEvent.click(screen.getByRole("button", { name: "Cambiar contraseña" }));
}

const value = (label: string) => (screen.getByLabelText(label) as HTMLInputElement).value;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("CuentaPage", () => {
  it("shows the money available", () => {
    stubPatch(() => Response.json(ana));
    renderCuenta();
    expect(value("Dólares")).toBe("100.00");
    expect(screen.getByText(/Ahora tienes \$100\.00/)).toBeDefined();
  });

  it("sends the money without a dollar sign or commas", async () => {
    const sent = stubPatch(() => Response.json({ ...ana, money_usd: "1250.50" }));
    renderCuenta();
    fireEvent.change(screen.getByLabelText("Dólares"), { target: { value: " $1,250.50 " } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));

    expect(await screen.findByText("Guardado. Comprar ya usa $1,250.50.")).toBeDefined();
    expect(sent).toEqual([{ money_usd: "1250.50" }]);
    expect(value("Dólares")).toBe("1250.50");
  });

  it("says in Spanish when the money looks wrong", async () => {
    stubPatch(() =>
      Response.json({ code: "money_looks_wrong", message: "..." }, { status: 422 }),
    );
    renderCuenta();
    fireEvent.change(screen.getByLabelText("Dólares"), { target: { value: "-5" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));

    expect((await screen.findByRole("alert")).textContent).toBe(
      "Escribe una cantidad entre $0 y $99,999.99, con hasta dos decimales.",
    );
  });

  it("does not send two new passwords that differ", () => {
    const sent = stubPatch(() => Response.json(ana));
    renderCuenta();
    typePasswords("old password", "new password 1", "new password 2");

    expect(screen.getByRole("alert").textContent).toBe("Las dos contraseñas nuevas no son iguales.");
    expect(sent).toEqual([]);
  });

  it("changes the password and clears the fields", async () => {
    const sent = stubPatch(() => Response.json(ana));
    renderCuenta();
    typePasswords("old password", "new password", "new password");

    expect(await screen.findByText("Contraseña cambiada.")).toBeDefined();
    expect(sent).toEqual([{ current_password: "old password", new_password: "new password" }]);
    expect(value("Contraseña actual")).toBe("");
    expect(value("Contraseña nueva")).toBe("");
    expect(value("Repite la contraseña nueva")).toBe("");
  });

  it("says when the current password is wrong", async () => {
    stubPatch(() => Response.json({ code: "wrong_password", message: "..." }, { status: 403 }));
    renderCuenta();
    typePasswords("wrong password", "new password", "new password");

    expect((await screen.findByRole("alert")).textContent).toBe(
      "La contraseña actual no es correcta.",
    );
    expect(value("Contraseña actual")).toBe("");
  });

  it("says when the server cannot be reached", async () => {
    stubPatch(() => {
      throw new TypeError("Failed to fetch");
    });
    renderCuenta();
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));

    expect((await screen.findByRole("alert")).textContent).toBe(
      "No se pudo guardar. Revisa tu conexión e inténtalo de nuevo.",
    );
  });
});
