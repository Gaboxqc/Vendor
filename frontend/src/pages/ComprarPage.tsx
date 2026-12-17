import { useQuery } from "@tanstack/react-query";
import { getFinds, retryWhileWaking } from "../api/client";
import { FindRow } from "../components/FindRow";
import { usd } from "../format";
import { SourcesNotice } from "../components/SourcesNotice";
import { useSlow } from "../useSlow";

type Props = {
  /** With no answer after this long, the server is probably waking up (decision 003). */
  wakeAfterMs?: number;
  /** While it wakes up, ask again this often, for about 90 seconds in all. */
  retryDelayMs?: number;
  /** What the seller has to spend. Nothing that costs more is in the list. */
  moneyUsd?: string;
};

/** Comprar: what to buy now, most profit first. Tap a product for its prices and costs. */
export function ComprarPage({ wakeAfterMs = 4000, retryDelayMs = 3000, moneyUsd }: Props) {
  const finds = useQuery({
    queryKey: ["finds"],
    queryFn: getFinds,
    retry: retryWhileWaking,
    retryDelay: retryDelayMs,
  });

  const slow = useSlow(finds.isPending, wakeAfterMs);

  let body;
  // After "Reintentar", show that it is asking again instead of the old error.
  if (finds.isPending || (finds.isError && finds.isFetching)) {
    body = (
      <output className="block py-6 text-quiet">
        {slow || finds.failureCount > 0
          ? "Despertando el servidor. Puede tardar un minuto…"
          : "Buscando ofertas…"}
      </output>
    );
  } else if (finds.isError) {
    body = (
      <div role="alert" className="py-6">
        <p>No se pudo cargar la lista. Revisa tu conexión e inténtalo de nuevo.</p>
        <button
          type="button"
          onClick={() => void finds.refetch()}
          className="mt-4 min-h-11 border border-line px-5"
        >
          Reintentar
        </button>
      </div>
    );
  } else if (finds.data.items.length === 0) {
    body = (
      <p className="py-6 text-quiet">
        Ahora no hay nada que valga la pena comprar. La búsqueda corre tres veces al día.
      </p>
    );
  } else {
    body = (
      <ul>
        {finds.data.items.map((find) => (
          <FindRow key={find.product_id} find={find} />
        ))}
      </ul>
    );
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-8 sm:py-10">
      <h1 className="text-5xl font-light">Comprar</h1>
      <p className="mt-2 text-quiet">
        Lo que vale la pena comprar ahora, con más ganancia primero.
        {moneyUsd !== undefined && ` Solo lo que cuesta ${usd(moneyUsd)} o menos, con envío.`}
      </p>
      <SourcesNotice />
      <div className="mt-6 border-t border-line">{body}</div>
    </main>
  );
}
