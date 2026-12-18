import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, type ReactNode, useId, useState } from "react";
import {
  addSale,
  deletePurchase,
  deleteSale,
  getPurchases,
  type Purchase,
  retryWhileWaking,
  type SaleRow,
} from "../api/client";
import { purchaseProblem } from "../components/PurchaseForm";
import { day, nio, todayInManagua, usd } from "../format";
import { useSlow } from "../useSlow";
import { button, field, page, primary, title } from "../ui";

const PURCHASES = ["purchases"];

/**
 * After a sale changes, Comprar and Precios load again too: a seller's last sale is their selling
 * price for that product (task 24).
 */
function reloadAfterSale(queryClient: ReturnType<typeof useQueryClient>) {
  return Promise.all(
    [PURCHASES, ["finds"], ["price-checks"]].map((queryKey) =>
      queryClient.invalidateQueries({ queryKey }),
    ),
  );
}

/** Money as text to cents and back, so it is added without floats. */
const cents = (amount: string) => Math.round(Number(amount) * 100);
const dollars = (amountCents: number) => (amountCents / 100).toFixed(2);

/**
 * A profit in words. Yellow is only for money earned ("Screens" in design.md): a loss is plain
 * text and says "pérdida", so color never carries meaning alone.
 */
function Profit({ amount, label = "Ganás" }: { amount: string; label?: string }) {
  if (amount.startsWith("-")) {
    return <span>Pérdida de {usd(amount.slice(1))}</span>;
  }
  return (
    <span className="text-earned">{label ? `${label} ${usd(amount)}` : usd(amount)}</span>
  );
}

function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[auto_1fr] gap-x-4 border-b border-line py-2">
      <dt className="text-quiet">{label}</dt>
      <dd className="text-right">{children}</dd>
    </div>
  );
}

function units(count: number) {
  return count === 1 ? "1 unidad" : `${count} unidades`;
}

function SaleLine({ sale }: { sale: SaleRow }) {
  const queryClient = useQueryClient();
  const remove = useMutation({
    mutationFn: () => deleteSale(sale.sale_id),
    onSuccess: () => reloadAfterSale(queryClient),
  });
  return (
    <li className="border-b border-line py-1">
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <span className="py-2">
          {day(sale.sold_on)} · {nio(sale.price_nio)}
        </span>
        <Profit amount={sale.profit_usd} />
      </div>
      <button
        type="button"
        disabled={remove.isPending}
        onClick={() => remove.mutate()}
        className={`mb-2 ${button}`}
      >
        Borrar venta
      </button>
      {remove.isError && (
        <p role="alert" className="mb-2">
          {purchaseProblem(remove.error)}
        </p>
      )}
    </li>
  );
}

/** "Vendí una": one unit sold, for a price in córdobas, on a day up to today. */
function SaleForm({ purchaseId }: { purchaseId: number }) {
  const queryClient = useQueryClient();
  const id = useId();
  const [price, setPrice] = useState("");
  const [soldOn, setSoldOn] = useState(todayInManagua());
  const [hint, setHint] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () =>
      addSale(purchaseId, {
        price_nio: price.trim().replace(/^C\$/i, ""),
        sold_on: soldOn || null,
      }),
    onSuccess: async () => {
      setPrice("");
      await reloadAfterSale(queryClient);
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (price.includes(",")) {
      setHint("Escribí el precio sin comas, por ejemplo 5980.");
      return;
    }
    setHint(null);
    save.mutate();
  }

  return (
    <form onSubmit={submit} className="mt-4">
      <h3 className="text-lg">Vendí una</h3>
      <div className="mt-2 grid gap-3 sm:grid-cols-2">
        <label htmlFor={`${id}-price`} className="block">
          Precio de venta en córdobas
          <input
            id={`${id}-price`}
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
        <label htmlFor={`${id}-date`} className="block">
          Fecha de venta
          <input
            id={`${id}-date`}
            type="date"
            max={todayInManagua()}
            required
            value={soldOn}
            onChange={(event) => {
              setSoldOn(event.target.value);
              save.reset();
            }}
            className={field}
          />
        </label>
      </div>
      {(hint ?? save.error) && (
        <p role="alert" className="mt-2">
          {hint ?? (save.error ? purchaseProblem(save.error) : "")}
        </p>
      )}
      <button type="submit" disabled={save.isPending} className={`mt-3 ${primary}`}>
        Guardar venta
      </button>
    </form>
  );
}

/** Deleting a purchase takes its sales with it, so it asks first. */
function DeletePurchase({ purchase }: { purchase: Purchase }) {
  const queryClient = useQueryClient();
  const [asking, setAsking] = useState(false);
  const remove = useMutation({
    mutationFn: () => deletePurchase(purchase.purchase_id),
    onSuccess: () => reloadAfterSale(queryClient),
  });
  if (!asking) {
    return (
      <button type="button" onClick={() => setAsking(true)} className={`mt-4 ${button}`}>
        Borrar compra
      </button>
    );
  }
  return (
    <div role="alert" className="mt-4">
      <p>
        ¿Borrar esta compra
        {purchase.sold > 0 ? ` y sus ${purchase.sold === 1 ? "venta" : `${purchase.sold} ventas`}` : ""}?
        No se puede deshacer.
      </p>
      <div className="mt-2 flex flex-wrap gap-3">
        <button
          type="button"
          disabled={remove.isPending}
          onClick={() => remove.mutate()}
          className={button}
        >
          Sí, borrar
        </button>
        <button type="button" onClick={() => setAsking(false)} className={button}>
          Cancelar
        </button>
      </div>
      {remove.isError && <p className="mt-2">{purchaseProblem(remove.error)}</p>}
    </div>
  );
}

/** One purchase. Tapping it opens its costs, its sales and the form to add one. */
function PurchaseRow({ purchase }: { purchase: Purchase }) {
  const [open, setOpen] = useState(false);
  const detailsId = useId();
  const costEach = dollars(cents(purchase.paid_usd) + cents(purchase.shipping_usd));
  const expected = purchase.expected_profit_usd;
  const expectedForSold =
    expected === null ? null : dollars(cents(expected) * purchase.sold);

  return (
    <li className="border-b border-line py-2">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={detailsId}
        onClick={() => setOpen(!open)}
        className="-mx-4 block min-h-11 w-[calc(100%+2rem)] rounded-panel px-4 py-4 text-left transition-colors hover:bg-panel aria-expanded:bg-panel"
      >
        <span className="flex items-baseline justify-between gap-4">
          <span className="text-lg">{purchase.name}</span>
          <span className="shrink-0">
            {purchase.sold > 0 ? (
              <Profit amount={purchase.real_profit_usd} />
            ) : (
              <span className="text-quiet">Sin ventas</span>
            )}
          </span>
        </span>
        <span className="mt-1 block text-quiet">
          {day(purchase.bought_on)} · vendidas {purchase.sold} de {purchase.quantity} · cuesta{" "}
          {usd(costEach)} c/u
        </span>
      </button>

      {open && (
        <div id={detailsId} className="max-w-3xl pt-2 pb-6">
          <dl>
            <Detail label="Precio pagado">{usd(purchase.paid_usd)} c/u</Detail>
            <Detail label="Envío">{usd(purchase.shipping_usd)} c/u</Detail>
            <Detail label="Ganancia esperada">
              {expected === null ? (
                <span className="text-quiet">Sin precio local al comprar</span>
              ) : (
                <>
                  <Profit amount={expected} label="" /> c/u
                </>
              )}
            </Detail>
            {purchase.sold > 0 && (
              <>
                {expectedForSold !== null && (
                  <Detail label={`Esperada por ${units(purchase.sold)} vendida${purchase.sold === 1 ? "" : "s"}`}>
                    <Profit amount={expectedForSold} label="" />
                  </Detail>
                )}
                <Detail label="Ganancia real">
                  <Profit amount={purchase.real_profit_usd} label="" />
                </Detail>
              </>
            )}
          </dl>

          {purchase.sales.length > 0 && (
            <>
              <h3 className="mt-4 text-quiet">Ventas</h3>
              <ul>
                {purchase.sales.map((sale) => (
                  <SaleLine key={sale.sale_id} sale={sale} />
                ))}
              </ul>
            </>
          )}

          {purchase.sold < purchase.quantity ? (
            <SaleForm purchaseId={purchase.purchase_id} />
          ) : (
            <p className="mt-4 text-quiet">Todas vendidas.</p>
          )}
          <DeletePurchase purchase={purchase} />
        </div>
      )}
    </li>
  );
}

type Props = {
  wakeAfterMs?: number;
  retryDelayMs?: number;
};

/** Mis compras: what the seller bought and sold, with real profit next to expected profit. */
export function MisComprasPage({ wakeAfterMs = 4000, retryDelayMs = 3000 }: Props) {
  const purchases = useQuery({
    queryKey: PURCHASES,
    queryFn: getPurchases,
    retry: retryWhileWaking,
    retryDelay: retryDelayMs,
  });
  const slow = useSlow(purchases.isPending, wakeAfterMs);

  let body;
  if (purchases.isPending || (purchases.isError && purchases.isFetching)) {
    body = (
      <output className="block py-6 text-quiet">
        {slow || purchases.failureCount > 0
          ? "Despertando el servidor. Puede tardar un minuto…"
          : "Cargando tus compras…"}
      </output>
    );
  } else if (purchases.isError) {
    body = (
      <div role="alert" className="py-6">
        <p>No se pudo cargar la lista. Revisá tu conexión e intentalo de nuevo.</p>
        <button
          type="button"
          onClick={() => void purchases.refetch()}
          className={`mt-4 ${button}`}
        >
          Reintentar
        </button>
      </div>
    );
  } else if (purchases.data.items.length === 0) {
    body = (
      <p className="py-6 text-quiet">
        Aún no tenés compras. Abrí un producto en Comprar y tocá «Guardar compra» cuando lo
        compres.
      </p>
    );
  } else {
    body = (
      <ul>
        {purchases.data.items.map((purchase) => (
          <PurchaseRow key={purchase.purchase_id} purchase={purchase} />
        ))}
      </ul>
    );
  }

  return (
    <main className={page}>
      <h1 className={title}>Mis compras</h1>
      <p className="mt-3 max-w-2xl text-lg text-quiet">
        Lo que compraste y vendiste, con la ganancia real junto a la esperada. Solo vos lo ves.
      </p>
      <div className="mt-8 border-t border-line">{body}</div>
    </main>
  );
}
