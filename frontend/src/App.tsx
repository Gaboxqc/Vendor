import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { getMe, logOut, retryWhileWaking } from "./api/client";
import { AdministrarPage } from "./pages/AdministrarPage";
import { ComprarPage } from "./pages/ComprarPage";
import { CuentaPage } from "./pages/CuentaPage";
import { LoginPage } from "./pages/LoginPage";
import { MisComprasPage } from "./pages/MisComprasPage";
import { PreciosPage } from "./pages/PreciosPage";
import { forgetAccount, ME } from "./queryClient";
import { useSlow } from "./useSlow";

type Props = {
  /** With no answer after this long, the server is probably waking up (decision 003). */
  wakeAfterMs?: number;
  /** While it wakes up, ask again this often. */
  retryDelayMs?: number;
};

/** The screens a seller moves between with the header. Administrar is only for the admin. */
const SCREENS = [
  { id: "comprar", label: "Comprar", adminOnly: false },
  { id: "precios", label: "Precios", adminOnly: false },
  { id: "compras", label: "Mis compras", adminOnly: false },
  { id: "cuenta", label: "Cuenta", adminOnly: false },
  { id: "administrar", label: "Administrar", adminOnly: true },
] as const;
type Screen = (typeof SCREENS)[number]["id"];

/** Asks who is logged in, then shows the login screen or the app. */
export function App({ wakeAfterMs = 4000, retryDelayMs = 3000 }: Props) {
  const queryClient = useQueryClient();
  const me = useQuery({
    queryKey: ME,
    queryFn: getMe,
    retry: retryWhileWaking,
    retryDelay: retryDelayMs,
    staleTime: Infinity,
  });
  const logout = useMutation({
    mutationFn: logOut,
    onSuccess: () => {
      forgetAccount(queryClient);
      setCurrent("comprar");
    },
  });
  const slow = useSlow(me.isPending, wakeAfterMs);
  const [current, setCurrent] = useState<Screen>("comprar");

  if (me.isPending || (me.isError && me.isFetching)) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-8 sm:py-10">
        <h1 className="text-5xl font-light">Vendor</h1>
        <output className="mt-8 block text-quiet">
          {slow || me.failureCount > 0
            ? "Despertando el servidor. Puede tardar un minuto…"
            : "Abriendo…"}
        </output>
      </main>
    );
  }
  if (me.isError) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-8 sm:py-10">
        <h1 className="text-5xl font-light">Vendor</h1>
        <div role="alert" className="mt-8">
          <p>No se pudo contactar el servidor. Revisa tu conexión e inténtalo de nuevo.</p>
          <button
            type="button"
            onClick={() => void me.refetch()}
            className="mt-4 min-h-11 border border-line px-5"
          >
            Reintentar
          </button>
        </div>
      </main>
    );
  }
  if (me.data === null) return <LoginPage />;
  const isAdmin = me.data.is_admin;

  return (
    <>
      <header className="mx-auto flex max-w-2xl flex-wrap items-center gap-x-4 gap-y-2 px-4 pt-4">
        <nav className="flex flex-wrap gap-2">
          {SCREENS.filter((item) => isAdmin || !item.adminOnly).map((item) => (
            <button
              key={item.id}
              type="button"
              aria-current={current === item.id ? "page" : undefined}
              onClick={() => setCurrent(item.id)}
              className="min-h-11 px-3 underline-offset-8 aria-[current=page]:underline"
            >
              {item.label}
            </button>
          ))}
        </nav>
        {/* The name and Salir wrap together, so a narrow screen never splits them. */}
        <div className="ml-auto flex items-center gap-4">
          <span className="text-quiet">{me.data.username}</span>
          <button
            type="button"
            disabled={logout.isPending}
            onClick={() => logout.mutate()}
            className="min-h-11 border border-line px-5 disabled:text-quiet"
          >
            Salir
          </button>
        </div>
      </header>
      {logout.isError && (
        <p role="alert" className="mx-auto max-w-2xl px-4 pt-2">
          No se pudo salir. Inténtalo de nuevo.
        </p>
      )}
      {current === "precios" ? (
        <PreciosPage wakeAfterMs={wakeAfterMs} retryDelayMs={retryDelayMs} />
      ) : current === "compras" ? (
        <MisComprasPage wakeAfterMs={wakeAfterMs} retryDelayMs={retryDelayMs} />
      ) : current === "cuenta" ? (
        <CuentaPage me={me.data} />
      ) : current === "administrar" && isAdmin ? (
        <AdministrarPage me={me.data} />
      ) : (
        <ComprarPage
          wakeAfterMs={wakeAfterMs}
          retryDelayMs={retryDelayMs}
          moneyUsd={me.data.money_usd}
        />
      )}
    </>
  );
}
