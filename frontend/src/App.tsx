import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogOut, Package, Settings, ShoppingCart, Tag, User } from "lucide-react";
import { useState } from "react";
import { getMe, logOut, retryWhileWaking } from "./api/client";
import { AdministrarPage } from "./pages/AdministrarPage";
import { ComprarPage } from "./pages/ComprarPage";
import { CuentaPage } from "./pages/CuentaPage";
import { Wordmark } from "./components/Wordmark";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MisComprasPage } from "./pages/MisComprasPage";
import { PreciosPage } from "./pages/PreciosPage";
import { forgetAccount, ME } from "./queryClient";
import { button, page, title } from "./ui";
import { useSlow } from "./useSlow";

type Props = {
  /** With no answer after this long, the server is probably waking up (decision 003). */
  wakeAfterMs?: number;
  /** While it wakes up, ask again this often. */
  retryDelayMs?: number;
};

/** The screens a seller moves between with the header. Administrar is only for the admin. */
const SCREENS = [
  { id: "comprar", label: "Comprar", icon: ShoppingCart, adminOnly: false },
  { id: "precios", label: "Precios", icon: Tag, adminOnly: false },
  { id: "compras", label: "Mis compras", icon: Package, adminOnly: false },
  { id: "cuenta", label: "Cuenta", icon: User, adminOnly: false },
  { id: "administrar", label: "Administrar", icon: Settings, adminOnly: true },
] as const;
type Screen = (typeof SCREENS)[number]["id"];

/** Asks who is logged in, then shows the home page, the login screen or the app. */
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
      setLoggingIn(false);
    },
  });
  const slow = useSlow(me.isPending, wakeAfterMs);
  const [current, setCurrent] = useState<Screen>("comprar");
  /** Someone logged out sees the home page until they choose Entrar. */
  const [loggingIn, setLoggingIn] = useState(false);

  if (me.isPending || (me.isError && me.isFetching)) {
    return (
      <main className={page}>
        <h1 className={title}>Vendor</h1>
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
      <main className={page}>
        <h1 className={title}>Vendor</h1>
        <div role="alert" className="mt-8">
          <p>No se pudo contactar el servidor. Revisá tu conexión e intentalo de nuevo.</p>
          <button
            type="button"
            onClick={() => void me.refetch()}
            className={`mt-4 ${button}`}
          >
            Reintentar
          </button>
        </div>
      </main>
    );
  }
  if (me.data === null) {
    return loggingIn ? (
      <LoginPage onBack={() => setLoggingIn(false)} />
    ) : (
      <LandingPage onEnter={() => setLoggingIn(true)} />
    );
  }
  const isAdmin = me.data.is_admin;

  return (
    <>
      <header className="sticky top-0 z-10 border-b border-line bg-background/85 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6 lg:px-8">
          <Wordmark />
          {/* On a phone the screens get their own row, under the name and Salir. */}
          <nav className="order-last -mx-1 flex w-full gap-1 overflow-x-auto md:order-none md:mx-0 md:w-auto">
            {SCREENS.filter((item) => isAdmin || !item.adminOnly).map((item) => (
              <button
                key={item.id}
                type="button"
                aria-current={current === item.id ? "page" : undefined}
                onClick={() => setCurrent(item.id)}
                className="inline-flex min-h-11 shrink-0 items-center gap-2 px-3 text-quiet transition-colors hover:text-text aria-[current=page]:bg-earned aria-[current=page]:font-semibold aria-[current=page]:text-on-earned"
              >
                <item.icon aria-hidden="true" className="hidden size-4 sm:block" />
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
              className={`gap-2 ${button}`}
            >
              <LogOut aria-hidden="true" className="size-4" />
              Salir
            </button>
          </div>
        </div>
      </header>
      {logout.isError && (
        <p role="alert" className="mx-auto max-w-6xl px-4 pt-2 sm:px-6 lg:px-8">
          No se pudo salir. Intentalo de nuevo.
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
