import { useQuery } from "@tanstack/react-query";
import { useId, useLayoutEffect, useRef, useState } from "react";
import { ApiError, getListing, retryWhileWaking } from "../api/client";

const button = "min-h-11 border border-line px-4 disabled:text-quiet";

function problem(error: unknown): string {
  if (error instanceof ApiError && error.code === "no_price") {
    return "Este producto todavía no tiene precio local para el anuncio.";
  }
  return "No se pudo cargar el texto. Revisa tu conexión e inténtalo de nuevo.";
}

/** Grow the box with its text, so a long name wrapped on a phone never hides the price. */
function fitHeight(box: HTMLTextAreaElement | null) {
  if (box === null) return;
  box.style.height = "auto";
  box.style.height = `${box.scrollHeight + 2}px`;
}

/**
 * The text to paste on Marketplace. It can be edited here, and "Copiar" copies it as it is now,
 * edits included. Edits are not saved: the text starts again each time the product opens
 * (decision 029). Vendor never posts anything.
 */
function Editor({ text }: { text: string }) {
  const id = useId();
  const field = useRef<HTMLTextAreaElement>(null);
  const [value, setValue] = useState(text);
  const [copied, setCopied] = useState<"yes" | "no" | null>(null);

  // A turned phone wraps the text again, so its height is worked out again too.
  useLayoutEffect(() => {
    const refit = () => fitHeight(field.current);
    refit();
    window.addEventListener("resize", refit);
    return () => window.removeEventListener("resize", refit);
  }, []);

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied("yes");
    } catch {
      // Some browsers refuse the clipboard. Select the text so a long press can copy it.
      field.current?.select();
      setCopied("no");
    }
  }

  return (
    <>
      <label htmlFor={id} className="block text-quiet">
        Texto para Marketplace
      </label>
      <textarea
        id={id}
        ref={field}
        value={value}
        rows={3}
        onChange={(event) => {
          setValue(event.target.value);
          setCopied(null);
          fitHeight(event.target);
        }}
        className="mt-2 block w-full resize-none overflow-hidden border border-line bg-panel p-3"
      />
      <button type="button" onClick={() => void copy()} className={`mt-2 ${button}`}>
        Copiar
      </button>
      <output className="mt-2 block">
        {copied === "yes" && "Copiado. Pégalo en Marketplace."}
        {copied === "no" && "No se pudo copiar. Mantén presionado el texto y cópialo."}
      </output>
    </>
  );
}

/** The listing text of one product on Comprar. */
export function ListingText({ productId }: { productId: number }) {
  const listing = useQuery({
    queryKey: ["listing", productId],
    queryFn: () => getListing(productId),
    retry: retryWhileWaking,
  });

  return (
    <section className="mt-4">
      {listing.isPending && <p className="text-quiet">Cargando el texto para Marketplace…</p>}
      {listing.isError && <p role="alert">{problem(listing.error)}</p>}
      {listing.data && <Editor key={listing.data.text} text={listing.data.text} />}
    </section>
  );
}
