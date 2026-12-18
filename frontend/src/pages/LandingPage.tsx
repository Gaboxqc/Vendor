import {
  ArrowRight,
  Calculator,
  EyeOff,
  LogIn,
  Search,
  ShoppingCart,
  Store,
  Wallet,
} from "lucide-react";
import type { ReactNode } from "react";
import { Wordmark } from "../components/Wordmark";
import comprarDesktop from "../assets/landing/comprar-desktop.jpg";
import comprarPhone from "../assets/landing/comprar-phone.jpg";
import comprasPhone from "../assets/landing/compras-phone.jpg";
import preciosPhone from "../assets/landing/precios-phone.jpg";
import { button, primary } from "../ui";
import { useCountUp, useReveal } from "../useReveal";

const wide = "mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8";

/** One worked example, with the numbers of the buying rule in requirements.md. */
const EXAMPLE = {
  name: "Samsung Galaxy A57 128GB",
  amazon: 200,
  shipping: 35,
  saleCost: 3,
  profit: 63.44,
  sellNio: "C$11,040",
};

const STEPS = [
  {
    title: "Encontrá ofertas",
    icon: Search,
    text: "Vendor lee DealNews tres veces al día y te guarda los descuentos de tecnología en Amazon.",
  },
  {
    title: "Buscá el precio aquí",
    icon: Store,
    text: "Vendor lee Siman y Walmart Nicaragua. Si falta un precio de Marketplace, te pide que lo busqués y lo escribás.",
  },
  {
    title: "Mirá la cuenta hecha",
    icon: Calculator,
    text: "Envío a $7 por libra, o $35 por un teléfono. Se vende 8% bajo el precio local más barato, menos $3 por vender.",
  },
  {
    title: "Comprá lo que conviene",
    icon: ShoppingCart,
    text: "Solo aparece lo que deja al menos 25% de lo que gastás, y nunca menos de $15.",
  },
];

function dollars(amount: number) {
  return `$${amount.toFixed(2)}`;
}

/** A screenshot inside a phone. */
function Phone({ src, alt, className = "" }: { src: string; alt: string; className?: string }) {
  return (
    <div
      className={`overflow-hidden rounded-[2.25rem] border-[6px] border-raised bg-panel shadow-2xl shadow-black/50 ${className}`}
    >
      <img src={src} alt={alt} className="block w-full" loading="lazy" />
    </div>
  );
}

/** A screenshot inside a browser window. */
function Browser({ src, alt }: { src: string; alt: string }) {
  return (
    <div className="overflow-hidden rounded-panel border border-line bg-panel shadow-2xl shadow-black/50">
      <div aria-hidden="true" className="flex items-center gap-2 border-b border-line px-4 py-3">
        <span className="size-3 rounded-full bg-line" />
        <span className="size-3 rounded-full bg-line" />
        <span className="size-3 rounded-full bg-line" />
        <span className="ml-4 rounded-full bg-background px-4 py-1 text-sm text-quiet">
          gabrielmayorga.dev/vendor
        </span>
      </div>
      <img src={src} alt={alt} className="block w-full" loading="lazy" />
    </div>
  );
}

function Section({ id, children }: { id?: string; children: ReactNode }) {
  const { ref, reveal } = useReveal<HTMLElement>();
  return (
    <section ref={ref} id={id} data-reveal={reveal} className={`${wide} py-20 sm:py-28`}>
      {children}
    </section>
  );
}

/** The worked example: what the phone costs, and what is left, drawn as one line. */
function Example() {
  const { ref, shown } = useReveal<HTMLDivElement>();
  const profit = useCountUp(EXAMPLE.profit, shown);
  const total = EXAMPLE.amazon + EXAMPLE.shipping + EXAMPLE.saleCost + EXAMPLE.profit;
  const parts = [
    { label: "Amazon", amount: EXAMPLE.amazon, color: "bg-cost" },
    { label: "Envío", amount: EXAMPLE.shipping, color: "bg-line" },
    { label: "Vender", amount: EXAMPLE.saleCost, color: "bg-line" },
  ];
  return (
    <div ref={ref} className="rounded-panel border border-line bg-panel p-6 sm:p-10">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
        <p className="text-lg">{EXAMPLE.name}</p>
        <p className="text-quiet">Se vende en {EXAMPLE.sellNio}</p>
      </div>
      <div aria-hidden="true" className="mt-6 flex h-14 gap-1.5 sm:h-20">
        {parts.map((part) => (
          <div
            key={part.label}
            className={`rounded-xl ${part.color}`}
            style={{ width: `${(part.amount / total) * 100}%` }}
          />
        ))}
        <div
          className={`flex-1 rounded-xl bg-earned ${shown ? "fill" : "scale-x-0"}`}
          style={{ animationDelay: "0.2s" }}
        />
      </div>
      <dl className="mt-6 grid grid-cols-2 gap-6 sm:grid-cols-4">
        {parts.map((part) => (
          <div key={part.label}>
            <dt className="text-quiet">{part.label}</dt>
            <dd className="mt-1 text-xl">{dollars(part.amount)}</dd>
          </div>
        ))}
        <div>
          <dt className="text-quiet">Ganás</dt>
          <dd className="display mt-1 text-3xl text-earned sm:text-4xl">
            <span aria-hidden="true">{dollars(profit)}</span>
            <span className="sr-only">{dollars(EXAMPLE.profit)}</span>
          </dd>
        </div>
      </dl>
    </div>
  );
}

function Steps() {
  const { ref, shown } = useReveal<HTMLOListElement>();
  return (
    <ol ref={ref} className="mt-12 grid gap-10 sm:grid-cols-2 lg:grid-cols-4 lg:gap-8">
      {STEPS.map((step, index) => (
        <li key={step.title}>
          <div aria-hidden="true" className="h-1 overflow-hidden rounded-full bg-line">
            <div
              className="h-full origin-left rounded-full bg-earned transition-transform duration-700"
              style={{
                transform: shown ? "scaleX(1)" : "scaleX(0)",
                transitionDelay: `${index * 250}ms`,
              }}
            />
          </div>
          <div className="mt-6 flex items-center justify-between">
            <p className="display text-5xl text-quiet">{index + 1}</p>
            <span className="grid size-12 place-items-center rounded-2xl bg-panel text-earned">
              <step.icon aria-hidden="true" className="size-6" />
            </span>
          </div>
          <h3 className="mt-4 text-xl font-semibold">{step.title}</h3>
          <p className="mt-2 text-quiet">{step.text}</p>
        </li>
      ))}
    </ol>
  );
}

/** The home page: what Vendor does, for anyone who is not logged in. */
export function LandingPage({ onEnter }: { onEnter: () => void }) {
  return (
    <div className="overflow-x-clip">
      <header className="sticky top-0 z-10 border-b border-line bg-background/85 backdrop-blur">
        <div className={`${wide} flex items-center gap-8 py-3`}>
          <Wordmark />
          <nav className="hidden gap-6 text-quiet md:flex">
            <a href="#como" className="transition-colors hover:text-text">
              Cómo funciona
            </a>
            <a href="#app" className="transition-colors hover:text-text">
              La app
            </a>
            <a href="#regla" className="transition-colors hover:text-text">
              La regla
            </a>
          </nav>
          <button type="button" onClick={onEnter} className={`ml-auto gap-2 ${primary}`}>
            <LogIn aria-hidden="true" className="size-4" />
            Entrar
          </button>
        </div>
      </header>

      <main>
        <div className={`${wide} grid items-center gap-16 py-16 sm:py-24 lg:grid-cols-[1.15fr_1fr]`}>
          <div>
            <h1 className="display rise text-4xl sm:text-6xl xl:text-7xl">
              Comprá en Amazon solo lo que deja ganancia en Nicaragua.
            </h1>
            <p
              className="rise mt-8 max-w-xl text-lg text-quiet sm:text-xl"
              style={{ animationDelay: "0.15s" }}
            >
              Vendor revisa ofertas de tecnología tres veces al día, las compara con lo que
              cuestan en tiendas de aquí y te dice cuáles valen la pena, cuánto cuesta traerlas y
              cuánto ganás.
            </p>
            <div className="rise mt-10 flex flex-wrap gap-3" style={{ animationDelay: "0.3s" }}>
              <button type="button" onClick={onEnter} className={`${primary} gap-2 px-7 text-lg`}>
                Entrar a Vendor
                <ArrowRight aria-hidden="true" className="size-5" />
              </button>
              <a href="#como" className={`${button} px-7 text-lg`}>
                Cómo funciona
              </a>
            </div>
          </div>

          <div className="rise relative mx-auto w-full max-w-sm" style={{ animationDelay: "0.4s" }}>
            <div
              aria-hidden="true"
              className="absolute inset-x-0 top-1/4 -z-10 mx-auto aspect-square w-[85%] rounded-full bg-earned/15 blur-3xl"
            />
            <Phone src={comprarPhone} alt="Comprar en un teléfono: productos con su ganancia" />
            <p
              aria-hidden="true"
              className="float absolute -top-6 -left-8 hidden sm:block rounded-2xl bg-earned px-4 py-3 font-semibold text-on-earned shadow-xl shadow-black/40 sm:-left-16"
            >
              Ganás $127.83
            </p>
            <p
              aria-hidden="true"
              className="float absolute -bottom-7 -right-8 hidden sm:block rounded-2xl border border-line bg-raised px-4 py-3 shadow-xl shadow-black/40 sm:-right-14"
              style={{ animationDelay: "-3s" }}
            >
              <span className="block text-sm text-quiet">Walmart</span>
              C$12,000
            </p>
          </div>
        </div>

        <Section>
          <h2 className="display max-w-2xl text-3xl sm:text-5xl">
            Cada oferta llega con la cuenta hecha.
          </h2>
          <p className="mt-6 max-w-2xl text-lg text-quiet">
            Lo gris es lo que gastás. Lo amarillo es lo que queda para vos después de pagar el
            producto, el envío y la venta.
          </p>
          <div className="mt-12">
            <Example />
          </div>
        </Section>

        <Section id="como">
          <h2 className="display text-3xl sm:text-5xl">Cómo funciona</h2>
          <Steps />
        </Section>

        <Section id="app">
          <h2 className="display max-w-3xl text-3xl sm:text-5xl">
            Hecha para el teléfono y la computadora.
          </h2>
          <p className="mt-6 max-w-2xl text-lg text-quiet">
            Tocá un producto para ver sus precios, el envío y un texto listo para publicar en
            Marketplace.
          </p>
          <div className="mt-12">
            <Browser
              src={comprarDesktop}
              alt="Comprar en la computadora, con un producto abierto y sus detalles"
            />
          </div>
          <div className="-mx-4 mt-16 flex snap-x snap-mandatory gap-6 overflow-x-auto px-4 pb-4 sm:mx-0 sm:grid sm:grid-cols-3 sm:gap-8 sm:overflow-visible sm:px-0">
            <figure className="w-[78%] shrink-0 snap-center sm:w-auto">
              <Phone src={comprarPhone} alt="Comprar en un teléfono" className="mx-auto max-w-72" />
              <figcaption className="mx-auto mt-6 max-w-72">
                <strong className="block font-semibold">Comprar</strong>
                <span className="text-quiet">Lo que vale la pena, con más ganancia primero.</span>
              </figcaption>
            </figure>
            <figure className="w-[78%] shrink-0 snap-center sm:w-auto">
              <Phone src={preciosPhone} alt="Precios en un teléfono" className="mx-auto max-w-72" />
              <figcaption className="mx-auto mt-6 max-w-72">
                <strong className="block font-semibold">Precios</strong>
                <span className="text-quiet">
                  Los precios que faltan, con el mínimo que necesita cada uno.
                </span>
              </figcaption>
            </figure>
            <figure className="w-[78%] shrink-0 snap-center sm:w-auto">
              <Phone src={comprasPhone} alt="Mis compras en un teléfono" className="mx-auto max-w-72" />
              <figcaption className="mx-auto mt-6 max-w-72">
                <strong className="block font-semibold">Mis compras</strong>
                <span className="text-quiet">
                  Lo que ganaste de verdad, junto a lo que esperabas.
                </span>
              </figcaption>
            </figure>
          </div>
        </Section>

        <Section id="regla">
          <div className="grid gap-12 lg:grid-cols-[1.4fr_1fr] lg:gap-16">
            <div className="rounded-panel border border-line bg-panel p-8 sm:p-12">
              <h2 className="display text-3xl sm:text-5xl">La regla</h2>
              <p className="mt-8 text-2xl leading-snug sm:text-3xl" style={{ fontStretch: "112%" }}>
                Compra si Amazon cuesta igual o menos que el menor de (venta − $3) ÷ 1.25 y venta −
                $18, menos el envío.
              </p>
              <p className="mt-6 text-quiet">
                La venta es 8% menos que el precio local más barato, de productos nuevos y de los
                últimos 30 días.
              </p>
            </div>
            <div className="flex flex-col justify-center gap-10">
              <div>
                <h3 className="flex items-center gap-3 text-xl font-semibold">
                  <Wallet aria-hidden="true" className="size-5 text-earned" />
                  Tu negocio, tus números
                </h3>
                <p className="mt-2 text-quiet">
                  Cada vendedor lleva su propio dinero, sus compras y sus ventas. Nadie ve lo que
                  compraste ni quién escribió un precio.
                </p>
              </div>
              <div>
                <h3 className="flex items-center gap-3 text-xl font-semibold">
                  <EyeOff aria-hidden="true" className="size-5 text-earned" />
                  Lo que no hace
                </h3>
                <p className="mt-2 text-quiet">
                  No lee Amazon ni Facebook, no compra por vos y no publica nada. Los precios de
                  Marketplace los escribís vos.
                </p>
              </div>
            </div>
          </div>
        </Section>

        <Section>
          <div className="flex flex-col items-start gap-8 rounded-panel bg-earned p-8 text-on-earned sm:p-14 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <h2 className="display text-3xl sm:text-5xl">¿Ya tenés cuenta?</h2>
              <p className="mt-4 max-w-xl text-lg">
                Las cuentas son por invitación. Si no tenés una, pedísela al administrador.
              </p>
            </div>
            <button
              type="button"
              onClick={onEnter}
              className="inline-flex min-h-14 shrink-0 items-center gap-2 rounded-control bg-on-earned px-8 text-lg font-semibold text-text transition-opacity hover:opacity-90"
            >
              Entrar a Vendor
              <ArrowRight aria-hidden="true" className="size-5" />
            </button>
          </div>
        </Section>
      </main>

      <footer className={`${wide} flex flex-wrap justify-between gap-4 border-t border-line py-10 text-quiet`}>
        <Wordmark />
        <p>
          Código abierto en{" "}
          <a
            href="https://github.com/Gaboxqc/Vendor"
            className="underline underline-offset-4 hover:text-text"
          >
            GitHub
          </a>
          , licencia MIT.
        </p>
      </footer>
    </div>
  );
}
