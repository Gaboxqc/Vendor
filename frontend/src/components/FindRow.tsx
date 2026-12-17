import { type ReactNode, useId, useState } from "react";
import type { Find } from "../api/client";
import { day, moment, nio, safeUrl, usd } from "../format";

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
 * more local prices, striped means only one ("Screens" in design.md). The text next to it says the
 * same, so color never carries meaning alone.
 */
function ProfitBar({ find }: { find: Find }) {
  const spent = costCents(find);
  const profit = Math.round(Number(find.profit_usd) * 100);
  const profitShare = Math.max(4, Math.round((profit / Math.max(1, spent + profit)) * 100));
  const striped = find.prices.length < 2;
  return (
    <div aria-hidden="true" className="mt-3 flex h-2 w-full overflow-hidden">
      <div className="bg-quiet/60" style={{ width: `${100 - profitShare}%` }} />
      <div
        data-testid="profit-bar"
        data-striped={striped}
        className={striped ? "" : "bg-earned"}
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
        <span className="block text-quiet">Peso estimado, revísalo en Amazon</span>
      )}
    </>
  );
}

/** A product worth buying. Tapping it opens its prices and costs under it. */
export function FindRow({ find }: { find: Find }) {
  const [open, setOpen] = useState(false);
  const detailsId = useId();
  const priceCount =
    find.prices.length === 1 ? "1 precio local" : `${find.prices.length} precios locales`;

  return (
    <li className="border-b border-line">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={detailsId}
        onClick={() => setOpen(!open)}
        className="block min-h-11 w-full py-4 text-left"
      >
        <span className="flex items-baseline justify-between gap-4">
          <span className="text-lg">{find.name}</span>
          <span className="shrink-0 text-earned">Ganas {usd(find.profit_usd)}</span>
        </span>
        <span className="mt-1 block text-quiet">
          Cuesta {usd(cost(find))} · {priceCount}
        </span>
        <ProfitBar find={find} />
      </button>

      {open && (
        <div id={detailsId} className="pb-6">
          <dl>
            <Detail label="Precio en Amazon">
              {usd(find.amazon_usd)}
              <span className="block text-quiet">Leído el {moment(find.deal_seen_at)}</span>
            </Detail>
            <Detail label="Envío">
              <Shipping find={find} />
            </Detail>
            <Detail label="Precio máximo para comprar">{usd(find.max_usd)}</Detail>
            <Detail label="Precio de venta">{nio(find.sell_nio)}</Detail>
            <Detail label="Ganancia">
              <span className="text-earned">{usd(find.profit_usd)}</span>
            </Detail>
          </dl>

          <h3 className="mt-4 text-quiet">Precios locales</h3>
          <ul>
            {find.prices.map((price) => (
              <li
                key={price.shop_item_id ?? `typed-${price.typed_price_id}`}
                className="flex flex-wrap items-center justify-between gap-x-4 border-b border-line"
              >
                <span className="py-2">
                  {placeName(price.source)}: {nio(price.price_nio)}
                  <span className="text-quiet"> · {day(price.seen_on)}</span>
                </span>
                {price.url && (
                  <ExternalLink url={price.url}>{`Ver en ${price.source}`}</ExternalLink>
                )}
              </li>
            ))}
          </ul>

          <div className="mt-2">
            <ExternalLink url={find.deal_url}>Ver la oferta</ExternalLink>
          </div>
        </div>
      )}
    </li>
  );
}
