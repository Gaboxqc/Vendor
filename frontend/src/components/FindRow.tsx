import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useId, useState } from "react";
import { deletePrice, type Find, type LocalPrice, rejectMatch } from "../api/client";
import { day, moment, nio, safeUrl, usd } from "../format";
import { ListingText } from "./ListingText";
import { PurchaseForm } from "./PurchaseForm";
import { WeightForm } from "./WeightForm";
import { button } from "../ui";


/** Amazon price plus shipping, in cents, so text money is added without floats. */
function costCents(find: Find): number {
  const cents = (amount: string) => Math.round(Number(amount) * 100);
  return cents(find.amazon_usd) + cents(find.shipping_usd);
}

function cost(find: Find): string {
  return (costCents(find) / 100).toFixed(2);
}

/**
 * One line per product: grey for what it costs, yellow for the profit. Solid yellow means two or
 * more local prices, or the seller's own sale; striped means only one ("Screens" in design.md). The
 * text next to it says the same, so color never carries meaning alone.
 */
function ProfitBar({ find }: { find: Find }) {
  const spent = costCents(find);
  const profit = Math.round(Number(find.profit_usd) * 100);
  const profitShare = Math.max(4, Math.round((profit / Math.max(1, spent + profit)) * 100));
  const striped = !find.own_sale && find.prices.length < 2;
  return (
    <div aria-hidden="true" className="mt-4 flex h-2 w-full gap-1">
      <div className="rounded-full bg-cost" style={{ width: `${100 - profitShare}%` }} />
      <div
        data-testid="profit-bar"
        data-striped={striped}
        className={striped ? "rounded-full" : "rounded-full bg-earned"}
        style={{
          width: `${profitShare}%`,
          backgroundImage: striped
            ? "repeating-linear-gradient(135deg, var(--color-earned) 0 4px, transparent 4px 8px)"
            : undefined,
        }}
      />
    </div>
  );
}

/** Where a seller saw a price they typed. A shop price keeps the shop's own name. */
const TYPED_PLACES: Record<string, string> = {
  marketplace: "Marketplace",
  encuentra24: "Encuentra24",
  other_shop: "Otra tienda",
};

function placeName(source: string) {
  return TYPED_PLACES[source] ?? source;
}

function ExternalLink({ url, children }: { url: string; children: string }) {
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

function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[auto_1fr] gap-x-4 border-b border-line py-2">
      <dt className="text-quiet">{label}</dt>
      <dd className="text-right">{children}</dd>
    </div>
  );
}

function Shipping({ find }: { find: Find }) {
  if (find.weight_lb === null) {
    return <>{usd(find.shipping_usd)}, tarifa fija de teléfono</>;
  }
  return (
    <>
      {usd(find.shipping_usd)} por {find.weight_lb} lb
      {find.weight_source === "estimate" && (
        <span className="block text-quiet">Peso estimado, revisalo en Amazon</span>
      )}
    </>
  );
}

/**
 * One local price. A shop price can be marked as a different product, which stops it counting for
 * everyone, for good, so it asks first. A seller's own typed price can be deleted.
 */
function LocalPriceRow({ productId, price }: { productId: number; price: LocalPrice }) {
  const queryClient = useQueryClient();
  const [asking, setAsking] = useState(false);
  const refresh = () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ["finds"] }),
      queryClient.invalidateQueries({ queryKey: ["price-checks"] }),
    ]);
  const reject = useMutation({
    mutationFn: (shopItemId: number) => rejectMatch(productId, shopItemId),
    onSuccess: refresh,
  });
  const remove = useMutation({ mutationFn: deletePrice, onSuccess: refresh });
  const failed = reject.isError || remove.isError;
  const shopItemId = price.shop_item_id;
  const typedPriceId = price.typed_price_id;

  return (
    <li className="border-b border-line py-1">
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <span className="py-2">
          {placeName(price.source)}: {nio(price.price_nio)}
          <span className="text-quiet"> · {day(price.seen_on)}</span>
          {price.mine && <span className="text-quiet"> · tu precio</span>}
        </span>
        {price.url && <ExternalLink url={price.url}>{`Ver en ${price.source}`}</ExternalLink>}
      </div>
      {shopItemId != null && !asking && (
        <button type="button" onClick={() => setAsking(true)} className={`mb-2 ${button}`}>
          No es el mismo producto
        </button>
      )}
      {shopItemId != null && asking && (
        <div role="alert" className="mb-2">
          <p>¿Seguro? Este precio deja de contar para todos y no vuelve.</p>
          <div className="mt-2 flex flex-wrap gap-3">
            <button
              type="button"
              disabled={reject.isPending}
              onClick={() => reject.mutate(shopItemId)}
              className={button}
            >
              Sí, no es el mismo
            </button>
            <button type="button" onClick={() => setAsking(false)} className={button}>
              Cancelar
            </button>
          </div>
        </div>
      )}
      {price.mine && typedPriceId != null && (
        <button
          type="button"
          disabled={remove.isPending}
          onClick={() => remove.mutate(typedPriceId)}
          className={`mb-2 ${button}`}
        >
          Borrar mi precio
        </button>
      )}
      {failed && (
        <p role="alert" className="mb-2">
          No se pudo guardar. Revisá tu conexión e intentalo de nuevo.
        </p>
      )}
    </li>
  );
}

/** The shipping line, with a button to correct the weight from the Amazon page. */
function ShippingDetail({ find }: { find: Find }) {
  const [correcting, setCorrecting] = useState(false);
  return (
    <div className="border-b border-line py-2">
      <div className="grid grid-cols-[auto_1fr] gap-x-4">
        <dt className="text-quiet">Envío</dt>
        <dd className="text-right">
          <Shipping find={find} />
        </dd>
      </div>
      {find.weight_lb !== null &&
        (correcting ? (
          <WeightForm
            productId={find.product_id}
            weightLb={find.weight_source === "estimate" ? null : find.weight_lb}
            onSaved={() => setCorrecting(false)}
          />
        ) : (
          <button type="button" onClick={() => setCorrecting(true)} className={`mt-2 ${button}`}>
            Corregir peso
          </button>
        ))}
    </div>
  );
}

/** A product worth buying. Tapping it opens its prices, costs and listing text under it. */
export function FindRow({ find }: { find: Find }) {
  const [open, setOpen] = useState(false);
  const detailsId = useId();
  const priceCount = find.own_sale
    ? "según tu última venta"
    : find.prices.length === 1
      ? "1 precio local"
      : `${find.prices.length} precios locales`;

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
          <span className="text-lg">{find.name}</span>
          <span className="shrink-0 font-semibold text-earned">Ganás {usd(find.profit_usd)}</span>
        </span>
        <span className="mt-1 block text-quiet">
          Cuesta {usd(cost(find))} · {priceCount}
        </span>
        <ProfitBar find={find} />
      </button>

      {open && (
        <div id={detailsId} className="grid gap-x-16 pt-2 pb-6 lg:grid-cols-2">
          <div>
            <dl>
              <Detail label="Precio en Amazon">
                {usd(find.amazon_usd)}
                <span className="block text-quiet">Leído el {moment(find.deal_seen_at)}</span>
              </Detail>
              <ShippingDetail find={find} />
              <Detail label="Precio máximo para comprar">{usd(find.max_usd)}</Detail>
              <Detail label="Precio de venta">{nio(find.sell_nio)}</Detail>
              <Detail label="Ganancia">
                <span className="text-earned">{usd(find.profit_usd)}</span>
              </Detail>
            </dl>

            {find.own_sale && (
              <p className="mt-4">
                Tu última venta: {nio(find.own_sale.price_nio)}
                <span className="text-quiet"> · {day(find.own_sale.sold_on)}</span>
                <span className="block text-quiet">
                  Para vos cuenta tu venta, no los precios locales.
                </span>
              </p>
            )}
            {find.prices.length > 0 && <h3 className="mt-4 text-quiet">Precios locales</h3>}
            <ul>
              {find.prices.map((price) => (
                <LocalPriceRow
                  key={price.shop_item_id ?? `typed-${price.typed_price_id}`}
                  productId={find.product_id}
                  price={price}
                />
              ))}
            </ul>

            <div className="mt-2">
              <ExternalLink url={find.deal_url}>Ver la oferta</ExternalLink>
            </div>
          </div>
          <div>
            <ListingText productId={find.product_id} />

            <PurchaseForm productId={find.product_id} amazonUsd={find.amazon_usd} />
          </div>
        </div>
      )}
    </li>
  );
}
