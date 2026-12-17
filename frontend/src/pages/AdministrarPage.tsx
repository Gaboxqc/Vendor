import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import {
  type AccountRow,
  ApiError,
  changeAccount,
  changeSettings,
  createAccount,
  getAccounts,
  getSettings,
  type Me,
  type SharedSettings,
} from "../api/client";

const ACCOUNTS = ["accounts"] as const;
const SETTINGS = ["settings"] as const;

/** The API's error codes in Spanish. Anything else means the server could not be reached. */
function problem(error: Error): string {
  if (error instanceof ApiError) {
    switch (error.code) {
      case "username_taken":
        return "Ya existe una cuenta con ese nombre.";
      case "username_looks_wrong":
        return "El nombre puede tener de 1 a 50 letras sin tilde, números, puntos, guiones o guiones bajos, sin espacios.";
      case "password_too_short":
        return "La contraseña necesita al menos 8 caracteres.";
      case "setting_looks_wrong":
        return "Algún número no es válido. Usa punto para los decimales y no lo dejes vacío.";
      case "admin_only":
        return "Solo el administrador puede hacer esto.";
      case "not_found":
        return "Esa cuenta ya no existe. Recarga la página.";
    }
  }
  return "No se pudo guardar. Revisa tu conexión e inténtalo de nuevo.";
}

const field = "mt-2 block min-h-11 w-full border border-line bg-panel px-3";
const button = "min-h-11 border border-line px-5 disabled:text-quiet";

/** A new password for someone who forgot theirs. Ends their sessions and lifts a lockout. */
function ResetPassword({ account, onDone }: { account: AccountRow; onDone: () => void }) {
  const [password, setPassword] = useState("");
  const save = useMutation({
    mutationFn: () => changeAccount(account.id, { password }),
    onSuccess: () => setPassword(""),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <form onSubmit={submit} className="mt-4">
      <label className="block">
        Contraseña nueva para {account.username}
        <input
          name="reset-password"
          type="text"
          autoComplete="off"
          required
          minLength={8}
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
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
        <output className="mt-4 block">
          Contraseña cambiada. Dásela a {account.username}; su sesión se cerró.
        </output>
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <button type="submit" disabled={save.isPending} className={button}>
          {save.isPending ? "Guardando…" : "Guardar contraseña"}
        </button>
        <button type="button" onClick={onDone} className={button}>
          Cerrar
        </button>
      </div>
    </form>
  );
}

/** One account: its name, whether it is disabled, and what the admin can do to it. */
function AccountLine({ account, isMe }: { account: AccountRow; isMe: boolean }) {
  const queryClient = useQueryClient();
  const [resetting, setResetting] = useState(false);
  const toggle = useMutation({
    mutationFn: () => changeAccount(account.id, { disabled: !account.disabled }),
    onSuccess: (changed) =>
      queryClient.setQueryData<{ items: AccountRow[] }>(ACCOUNTS, (old) =>
        old ? { items: old.items.map((a) => (a.id === changed.id ? changed : a)) } : old,
      ),
  });

  return (
    <li className="border-t border-line py-4">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <span className={account.disabled ? "text-quiet line-through" : undefined}>
          {account.username}
        </span>
        <span className="text-quiet">
          {isMe ? "Tú, administrador" : account.disabled ? "Desactivada" : "Vendedor"}
        </span>
        {!isMe && (
          <div className="ml-auto flex flex-wrap gap-2">
            <button
              type="button"
              aria-expanded={resetting}
              onClick={() => setResetting(!resetting)}
              className={button}
            >
              Nueva contraseña
            </button>
            <button
              type="button"
              disabled={toggle.isPending}
              onClick={() => toggle.mutate()}
              className={button}
            >
              {account.disabled ? "Activar" : "Desactivar"}
            </button>
          </div>
        )}
      </div>
      {toggle.isError && (
        <p role="alert" className="mt-4">
          {problem(toggle.error)}
        </p>
      )}
      {resetting && <ResetPassword account={account} onDone={() => setResetting(false)} />}
    </li>
  );
}

/** A new seller. The admin gives them the first password; they change it in Cuenta. */
function NewAccountForm() {
  const queryClient = useQueryClient();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const save = useMutation({
    mutationFn: () => createAccount({ username, password }),
    onSuccess: () => {
      setUsername("");
      setPassword("");
      void queryClient.invalidateQueries({ queryKey: ACCOUNTS });
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <form onSubmit={submit} className="border-t border-line py-6">
      <h3 className="text-xl font-light">Cuenta nueva</h3>
      <label className="mt-4 block">
        Nombre de usuario
        <input
          name="new-username"
          autoComplete="off"
          autoCapitalize="none"
          required
          maxLength={50}
          value={username}
          onChange={(event) => {
            setUsername(event.target.value);
            save.reset();
          }}
          className={field}
        />
      </label>
      <label className="mt-4 block">
        Primera contraseña
        <input
          name="first-password"
          type="text"
          autoComplete="off"
          required
          minLength={8}
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
            save.reset();
          }}
          className={field}
        />
      </label>
      <p className="mt-4 text-quiet">
        Al menos 8 caracteres. Empieza con $100 disponibles y puede cambiar su contraseña en
        Cuenta.
      </p>
      {save.isError && (
        <p role="alert" className="mt-4">
          {problem(save.error)}
        </p>
      )}
      {save.isSuccess && (
        <output className="mt-4 block">
          Cuenta creada para {save.data.username}. Dale su contraseña.
        </output>
      )}
      <button type="submit" disabled={save.isPending} className={`mt-6 ${button}`}>
        {save.isPending ? "Creando…" : "Crear cuenta"}
      </button>
    </form>
  );
}

function AccountsSection({ me }: { me: Me }) {
  const accounts = useQuery({ queryKey: ACCOUNTS, queryFn: getAccounts });

  let list;
  if (accounts.isPending) {
    list = <output className="block py-4 text-quiet">Cargando cuentas…</output>;
  } else if (accounts.isError) {
    list = (
      <div role="alert" className="py-4">
        <p>No se pudieron cargar las cuentas.</p>
        <button type="button" onClick={() => void accounts.refetch()} className={`mt-4 ${button}`}>
          Reintentar
        </button>
      </div>
    );
  } else {
    list = (
      <ul className="mt-4">
        {accounts.data.items.map((account) => (
          <AccountLine
            key={account.id}
            account={account}
            isMe={account.username.toLowerCase() === me.username.toLowerCase()}
          />
        ))}
      </ul>
    );
  }

  return (
    <section className="py-6">
      <h2 className="text-2xl font-light">Cuentas</h2>
      <p className="mt-2 text-quiet">
        Desactivar una cuenta cierra su sesión al instante. Una contraseña nueva también.
      </p>
      {list}
      <NewAccountForm />
    </section>
  );
}

/** The settings form, in the order of requirements.md. Percentages are shown as percentages. */
const SETTING_FIELDS: { name: keyof SharedSettings; label: string }[] = [
  { name: "shipping_per_lb_usd", label: "Envío por libra (US$)" },
  { name: "phone_shipping_usd", label: "Envío de un teléfono (US$)" },
  { name: "profit_percent", label: "Ganancia buscada (% de lo gastado)" },
  { name: "min_profit_usd", label: "Ganancia mínima (US$)" },
  { name: "under_cheapest_percent", label: "Vender por debajo del precio local más barato (%)" },
  { name: "sale_cost_usd", label: "Costo de hacer una venta (US$)" },
  { name: "nio_per_usd", label: "Tipo de cambio (C$ por dólar)" },
];

function SettingsForm({ saved }: { saved: SharedSettings }) {
  const queryClient = useQueryClient();
  const [values, setValues] = useState(saved);
  const save = useMutation({
    mutationFn: () => {
      // Send only what changed, without spaces. A comma is left for the API to refuse: in
      // Spanish it can mean a decimal point, so dropping it could turn 36,62 into 3662.
      const change: Partial<SharedSettings> = {};
      for (const { name } of SETTING_FIELDS) {
        const value = values[name].trim();
        if (value !== saved[name]) change[name] = value;
      }
      return changeSettings(change);
    },
    onSuccess: (changed) => {
      queryClient.setQueryData(SETTINGS, changed);
      setValues(changed);
      // Comprar works out its list with these numbers, so drop the old one.
      queryClient.removeQueries({ queryKey: ["finds"] });
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate();
  }

  const unchanged = SETTING_FIELDS.every(({ name }) => values[name].trim() === saved[name]);

  return (
    <form onSubmit={submit}>
      {SETTING_FIELDS.map(({ name, label }) => (
        <label key={name} className="mt-4 block">
          {label}
          <input
            name={name}
            inputMode="decimal"
            autoComplete="off"
            required
            value={values[name]}
            onChange={(event) => {
              setValues({ ...values, [name]: event.target.value });
              save.reset();
            }}
            className={field}
          />
        </label>
      ))}
      {save.isError && (
        <p role="alert" className="mt-4">
          {problem(save.error)}
        </p>
      )}
      {save.isSuccess && (
        <output className="mt-4 block">Guardado. Comprar ya usa estos números para todos.</output>
      )}
      <button type="submit" disabled={save.isPending || unchanged} className={`mt-6 ${button}`}>
        {save.isPending ? "Guardando…" : "Guardar ajustes"}
      </button>
    </form>
  );
}

function SettingsSection() {
  const settings = useQuery({ queryKey: SETTINGS, queryFn: getSettings });

  let body;
  if (settings.isPending) {
    body = <output className="block py-4 text-quiet">Cargando ajustes…</output>;
  } else if (settings.isError) {
    body = (
      <div role="alert" className="py-4">
        <p>No se pudieron cargar los ajustes.</p>
        <button type="button" onClick={() => void settings.refetch()} className={`mt-4 ${button}`}>
          Reintentar
        </button>
      </div>
    );
  } else {
    body = <SettingsForm saved={settings.data} />;
  }

  return (
    <section className="border-t border-line py-6">
      <h2 className="text-2xl font-light">Ajustes</h2>
      <p className="mt-2 text-quiet">
        Los números de la regla de compra. Son los mismos para todos los vendedores.
      </p>
      {body}
    </section>
  );
}

/** Administrar: accounts and shared settings. Only the admin sees it. */
export function AdministrarPage({ me }: { me: Me }) {
  return (
    <main className="mx-auto max-w-2xl px-4 py-8 sm:py-10">
      <h1 className="text-5xl font-light">Administrar</h1>
      <div className="mt-6">
        <AccountsSection me={me} />
        <SettingsSection />
      </div>
    </main>
  );
}
