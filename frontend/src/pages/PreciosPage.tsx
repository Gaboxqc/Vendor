import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useRef, useState } from "react";
import {
  type Added,
  addPrice,
  ApiError,
  deletePrice,
  getPriceChecks,
  type NewPrice,
  type PriceCheck,
  retryWhileWaking,
} from "../api/client";
import { nio, safeUrl, usd } from "../format";
import { WeightForm } from "../components/WeightForm";
import { useSlow } from "../useSlow";

type Where = NewPrice["where"];

const PLACES: { value: Where; label: string }[] = [
  { value: "marketplace", label: "Marketplace" },
  { value: "encuentra24", label: "Encuentra24" },
  { value: "other_shop", label: "Otra tienda" },
];

const field = "mt-2 block min-h-11 w-full border border-line bg-panel px-3";
const button = "min-h-11 border border-line px-5 disabled:text-quiet";

/** The API's error codes in Spanish. Anything else means the server could not be reached. */
function problem(error: Error): string {
  if (error instanceof ApiError) {
    if (error.code === "price_looks_wrong") {
      return "Escribe el precio en córdobas, por ejemplo 6500 o 6500.50.";
    }
    if (error.code === "not_found") return "Esta oferta ya terminó. Ya no hace falta su precio.";
  }
  return "No se pudo guardar. Revisa tu conexión e inténtalo de nuevo.";
}

function isLow(error: Error | null): boolean {
  return error instanceof ApiError && error.code === "price_looks_low";
}

function Link({ url, children }: { url: string; children: string }) {
  const safe = safeUrl(url);
  if (safe === null) return null;
  return (
    <a
      href={safe}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex min-h-11 items-center underline underline-offset-4"
    >
      {children}
    </a>
  );
}

/** What the rule says now that the product has a price. Yellow only for the profit. */
function Verdict({ added }: { added: Added }) {
  const { answer } = added;
  if (answer.verdict === "buy" && answer.profit_usd && answer.max_usd) {
    return (
      <span>
        Conviene comprarlo. Ganancia <span className="text-earned">{usd(answer.profit_usd)}</span>
        {` si cuesta ${usd(answer.max_usd)} o menos en Amazon.`}
      </span>
    );
  }
  if (answer.verdict === "skip" && answer.max_usd && Number(answer.max_usd) <= 0) {
    return <span>No conviene: con ese precio no deja ganancia.</span>;
  }
  if (answer.verdict === "skip" && answer.max_usd) {
    return (
      <span>{`No conviene: con ese precio, solo conviene si cuesta ${usd(answer.max_usd)} o menos en Amazon.`}</span>
    );
  }
  return <span>Falta el peso del producto para saber si conviene.</span>;
}

/** A product the rule can answer for: its shipping and the price needed are known. */
type Priced = PriceCheck & { shipping_usd: string; needed_nio: string };

function isPriced(check: PriceCheck): check is Priced {
  return check.needed_nio !== null && check.shipping_usd !== null;
}

/**
 * A product nobody has weighed and with no estimate for its kind. Its weight comes first; once
 * saved, the list loads again and the product comes back with its price needed.
 */
function WeightCheckRow({ check }: { check: PriceCheck }) {
  return (
    <li className="border-b border-line py-5">
      <h2 className="text-xl">{check.name}</h2>
      <p className="mt-1 text-quiet">{`Amazon ${usd(check.amazon_usd)}`}</p>
      <p className="mt-1">
        Falta el peso. Búscalo en la página de Amazon, en los detalles del producto.
      </p>
      <Link url={check.deal_url}>Ver la oferta</Link>
      <WeightForm productId={check.product_id} />
    </li>
  );
}

/** One product to look up, with the form to type its price and, after that, the answer. */
function PriceCheckRow({ check }: { check: Priced }) {
  const queryClient = useQueryClient();
  const input = useRef<HTMLInputElement>(null);
  const [price, setPrice] = useState("");
  const [where, setWhere] = useState<Where>("marketplace");
  const [hint, setHint] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: (confirm: boolean) =>
      addPrice(check.product_id, { price_nio: price.trim().replace(/^C\$\s*/i, ""), where, confirm }),
    onSuccess: () => {
      // Comprar loads again next time. The checks are marked old but not reloaded, so this row
      // stays to show its answer.
      void queryClient.invalidateQueries({ queryKey: ["finds"] });
      void queryClient.invalidateQueries({ queryKey: ["price-checks"], refetchType: "none" });
    },
  });
  const undo = useMutation({
    mutationFn: (priceId: number) => deletePrice(priceId),
    onSuccess: () => {
      save.reset();
      setPrice("");
      void queryClient.invalidateQueries({ queryKey: ["finds"] });
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (price.includes(",")) {
      setHint("Escribe el precio sin comas, por ejemplo 6500.");
      return;
    }
    setHint(null);
    save.mutate(false);
  }

  const id = `price-${check.product_id}`;
  return (
    <li className="border-b border-line py-5">
      <h2 className="text-xl">{check.name}</h2>
      <p className="mt-1 text-quiet">
        {`Amazon ${usd(check.amazon_usd)} · envío ${usd(check.shipping_usd)}`}
      </p>
      <p className="mt-1">
        Precio necesario: <strong className="font-normal">{nio(check.needed_nio)}</strong> o más
      </p>
      <div className="flex flex-wrap gap-x-6">
        <Link url={check.search_url}>Buscar en Marketplace</Link>
        <Link url={check.deal_url}>Ver la oferta</Link>
      </div>

      {save.isSuccess ? (
        <div className="mt-3">
          <output className="block">
            {`Guardaste ${nio(save.data.price.price_nio)}. `}
            <Verdict added={save.data} />
          </output>
          {undo.isError && (
            <p role="alert" className="mt-2">
              No se pudo deshacer. Inténtalo de nuevo.
            </p>
          )}
          <button
            type="button"
            disabled={undo.isPending}
            onClick={() => {
              const priceId = save.data.price.typed_price_id;
              if (priceId != null) undo.mutate(priceId);
            }}
            className={`mt-3 ${button}`}
          >
            Deshacer
          </button>
        </div>
      ) : (
        <form onSubmit={submit} className="mt-3">
          <div className="flex flex-wrap gap-x-4">
            <label htmlFor={id} className="block min-w-40 flex-1">
              Precio en córdobas
              <input
                ref={input}
                id={id}
                name="price"
                inputMode="decimal"
                autoComplete="off"
                required
                value={price}
                onChange={(event) => {
                  setPrice(event.target.value);
                  setHint(null);
                  save.reset();
                }}
                className={field}
              />
            </label>
            <label className="block min-w-40 flex-1">
              Dónde lo viste
              <select
                name="where"
                value={where}
                onChange={(event) => setWhere(event.target.value as Where)}
                className={field}
              >
                {PLACES.map((place) => (
                  <option key={place.value} value={place.value}>
                    {place.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <p className="mt-2 text-quiet">Solo precios de productos nuevos.</p>
          {hint && (
            <p role="alert" className="mt-2">
              {hint}
            </p>
          )}
          {save.isError && isLow(save.error) ? (
            <div role="alert" className="mt-3">
              <p>
                ¿Seguro? Es menos del 60% del precio en Amazon. Revisa que sea de un producto nuevo
                y que no falte un cero.
              </p>
              <div className="mt-3 flex flex-wrap gap-3">
                <button
                  type="button"
                  disabled={save.isPending}
                  onClick={() => save.mutate(true)}
                  className={button}
                >
                  Sí, guardar
                </button>
                <button
                  type="button"
                  onClick={() => {
                    save.reset();
                    input.current?.focus();
                  }}
                  className={button}
                >
                  Corregir
                </button>
              </div>
            </div>
          ) : (
            <>
              {save.isError && (
                <p role="alert" className="mt-2">
                  {problem(save.error)}
                </p>
              )}
              <button type="submit" disabled={save.isPending} className={`mt-3 ${button}`}>
                Guardar
              </button>
            </>
          )}
        </form>
      )}
    </li>
  );
}

type Props = {
  /** With no answer after this long, the server is probably waking up (decision 003). */
  wakeAfterMs?: number;
  /** While it wakes up, ask again this often, for about 90 seconds in all. */
  retryDelayMs?: number;
};

/** Precios: up to 20 local prices to look up, best chance first, each with a field to type it. */
export function PreciosPage({ wakeAfterMs = 4000, retryDelayMs = 3000 }: Props) {
  const checks = useQuery({
    queryKey: ["price-checks"],
    queryFn: getPriceChecks,
    retry: retryWhileWaking,
    retryDelay: retryDelayMs,
  });
  const slow = useSlow(checks.isPending, wakeAfterMs);

  let body;
  if (checks.isPending || (checks.isError && checks.isFetching)) {
    body = (
      <output className="block py-6 text-quiet">
        {slow || checks.failureCount > 0
          ? "Despertando el servidor. Puede tardar un minuto…"
          : "Buscando precios que hacen falta…"}
      </output>
    );
  } else if (checks.isError) {
    body = (
      <div role="alert" className="py-6">
        <p>No se pudo cargar la lista. Revisa tu conexión e inténtalo de nuevo.</p>
        <button type="button" onClick={() => void checks.refetch()} className={`mt-4 ${button}`}>
          Reintentar
        </button>
      </div>
    );
  } else if (checks.data.items.length === 0) {
    body = (
      <p className="py-6 text-quiet">
        Ahora no hace falta ningún precio. La búsqueda corre tres veces al día.
      </p>
    );
  } else {
    body = (
      <ul>
        {checks.data.items.map((check) => (
          isPriced(check) ? (
            <PriceCheckRow key={check.product_id} check={check} />
          ) : (
            <WeightCheckRow key={check.product_id} check={check} />
          )
        ))}
      </ul>
    );
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-8 sm:py-10">
      <h1 className="text-5xl font-light">Precios</h1>
      <p className="mt-2 text-quiet">
        Busca estos productos nuevos en Marketplace o Encuentra24 y escribe el precio más bajo que
        veas. Si es el precio necesario o más, conviene comprarlo. Cada precio ayuda a todos, y
        nadie ve quién lo escribió.
      </p>
      <div className="mt-6 border-t border-line">{body}</div>
    </main>
  );
}
