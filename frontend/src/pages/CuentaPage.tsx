import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { ApiError, changeMe, type Me } from "../api/client";
import { usd } from "../format";
import { ME } from "../queryClient";

/** The API's error codes in Spanish. Anything else means the server could not be reached. */
function problem(error: Error): string {
  if (error instanceof ApiError) {
    if (error.code === "money_looks_wrong") {
      return "Escribe una cantidad entre $0 y $99,999.99, con hasta dos decimales.";
    }
    if (error.code === "wrong_password") return "La contraseña actual no es correcta.";
    if (error.code === "password_too_short") {
      return "La contraseña nueva necesita al menos 8 caracteres.";
    }
  }
  return "No se pudo guardar. Revisa tu conexión e inténtalo de nuevo.";
}

const field = "mt-2 block min-h-11 w-full border border-line bg-panel px-3";
const button = "mt-6 min-h-11 border border-line px-5 disabled:text-quiet";

/** Money available: Comprar leaves out anything that costs more, shipping included. */
function MoneyForm({ me }: { me: Me }) {
  const queryClient = useQueryClient();
  const [money, setMoney] = useState(me.money_usd);
  const save = useMutation({
    mutationFn: () => changeMe({ money_usd: money.trim().replace(/^\$/, "").replaceAll(",", "") }),
    onSuccess: (changed) => {
      queryClient.setQueryData(ME, changed);
      setMoney(changed.money_usd);
      // Drop the old list, so Comprar never shows what no longer fits the money.
      queryClient.removeQueries({ queryKey: ["finds"] });
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <form onSubmit={submit} className="border-t border-line py-6">
      <h2 className="text-2xl font-light">Dinero disponible</h2>
      <p className="mt-2 text-quiet">
        Ahora tienes {usd(me.money_usd)}. Comprar solo muestra lo que cuesta eso o menos, con
        envío.
      </p>
      <label className="mt-4 block">
        Dólares
        <input
          name="money"
          inputMode="decimal"
          autoComplete="off"
          required
          value={money}
          onChange={(event) => {
            setMoney(event.target.value);
            save.reset();
          }}
          className={field}
        />
      </label>
      {save.isError && (
        <p role="alert" className="mt-4">
          {problem(save.error)}
        </p>
      )}
      {save.isSuccess && (
        <output className="mt-4 block">Guardado. Comprar ya usa {usd(save.data.money_usd)}.</output>
      )}
      <button type="submit" disabled={save.isPending} className={button}>
        {save.isPending ? "Guardando…" : "Guardar"}
      </button>
    </form>
  );
}

/** A new password needs the current one. The other browsers are logged out; this one stays. */
function PasswordForm() {
  const queryClient = useQueryClient();
  const [current, setCurrent] = useState("");
  const [fresh, setFresh] = useState("");
  const [again, setAgain] = useState("");
  const [mismatch, setMismatch] = useState(false);
  const save = useMutation({
    mutationFn: () => changeMe({ current_password: current, new_password: fresh }),
    onSuccess: (changed) => {
      queryClient.setQueryData(ME, changed);
      setCurrent("");
      setFresh("");
      setAgain("");
    },
    onError: () => setCurrent(""),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.reset();
    const differ = fresh !== again;
    setMismatch(differ);
    if (!differ) save.mutate();
  }

  return (
    <form onSubmit={submit} className="border-t border-line py-6">
      <h2 className="text-2xl font-light">Contraseña</h2>
      <label className="mt-4 block">
        Contraseña actual
        <input
          name="current-password"
          type="password"
          autoComplete="current-password"
          required
          value={current}
          onChange={(event) => setCurrent(event.target.value)}
          className={field}
        />
      </label>
      <label className="mt-4 block">
        Contraseña nueva
        <input
          name="new-password"
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          value={fresh}
          onChange={(event) => setFresh(event.target.value)}
          className={field}
        />
      </label>
      <label className="mt-4 block">
        Repite la contraseña nueva
        <input
          name="new-password-again"
          type="password"
          autoComplete="new-password"
          required
          value={again}
          onChange={(event) => setAgain(event.target.value)}
          className={field}
        />
      </label>
      <p className="mt-4 text-quiet">
        Al menos 8 caracteres. Se cerrará la sesión en tus otros dispositivos.
      </p>
      {mismatch && (
        <p role="alert" className="mt-4">
          Las dos contraseñas nuevas no son iguales.
        </p>
      )}
      {save.isError && (
        <p role="alert" className="mt-4">
          {problem(save.error)}
        </p>
      )}
      {save.isSuccess && <output className="mt-4 block">Contraseña cambiada.</output>}
      <button type="submit" disabled={save.isPending} className={button}>
        {save.isPending ? "Cambiando…" : "Cambiar contraseña"}
      </button>
    </form>
  );
}

/** Cuenta: money available and password. */
export function CuentaPage({ me }: { me: Me }) {
  return (
    <main className="mx-auto max-w-2xl px-4 py-8 sm:py-10">
      <h1 className="text-5xl font-light">Cuenta</h1>
      <p className="mt-2 text-quiet">{me.username}</p>
      <div className="mt-6">
        <MoneyForm me={me} />
        <PasswordForm />
      </div>
    </main>
  );
}
