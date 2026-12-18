import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useId, useState } from "react";
import { ApiError, addPurchase } from "../api/client";
import { todayInManagua } from "../format";
import { field, primary } from "../ui";


/** The Spanish for an error when recording a purchase or a sale. */
export function purchaseProblem(error: Error): string {
  if (error instanceof ApiError) {
    switch (error.code) {
      case "price_looks_wrong":
        return "Escribí el precio con punto para los centavos, por ejemplo 99.00.";
      case "date_in_future":
        return "La fecha no puede ser después de hoy.";
      case "weight_needed":
        return "Este producto necesita su peso antes. Corrígelo arriba.";
      case "all_sold":
        return "Ya vendiste todas las unidades de esta compra.";
      case "not_found":
        return "Esta compra ya no existe.";
      case "invalid_request":
        return "Revisá los datos: la cantidad va de 1 a 99.";
    }
  }
  return "No se pudo guardar. Revisá tu conexión e intentalo de nuevo.";
}

type Props = {
  productId: number;
  /** The Amazon price now, to start the price field with. */
  amazonUsd: string;
};

/** "Lo compré": records units of a product in Mis compras, with the price paid for each. */
export function PurchaseForm({ productId, amazonUsd }: Props) {
  const queryClient = useQueryClient();
  const id = useId();
  const [quantity, setQuantity] = useState("1");
  const [paid, setPaid] = useState(amazonUsd);
  const [boughtOn, setBoughtOn] = useState(todayInManagua());
  const save = useMutation({
    mutationFn: () =>
      addPurchase({
        product_id: productId,
        quantity: Number(quantity),
        paid_usd: paid.trim().replace(/^\$/, ""),
        bought_on: boughtOn || null,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["purchases"] }),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate();
  }

  return (
    <form onSubmit={submit} className="mt-4 border-t border-line pt-4">
      <h3 className="text-lg">Lo compré</h3>
      <div className="mt-2 grid gap-3 sm:grid-cols-3">
        <label htmlFor={`${id}-quantity`} className="block">
          Cantidad
          <input
            id={`${id}-quantity`}
            type="number"
            min={1}
            max={99}
            required
            value={quantity}
            onChange={(event) => {
              setQuantity(event.target.value);
              save.reset();
            }}
            className={field}
          />
        </label>
        <label htmlFor={`${id}-paid`} className="block">
          Precio pagado por unidad, en dólares
          <input
            id={`${id}-paid`}
            inputMode="decimal"
            autoComplete="off"
            required
            value={paid}
            onChange={(event) => {
              setPaid(event.target.value);
              save.reset();
            }}
            className={field}
          />
        </label>
        <label htmlFor={`${id}-date`} className="block">
          Fecha
          <input
            id={`${id}-date`}
            type="date"
            max={todayInManagua()}
            required
            value={boughtOn}
            onChange={(event) => {
              setBoughtOn(event.target.value);
              save.reset();
            }}
            className={field}
          />
        </label>
      </div>
      {save.isError && (
        <p role="alert" className="mt-2">
          {purchaseProblem(save.error)}
        </p>
      )}
      {save.isSuccess && (
        <output className="mt-2 block">Guardado en Mis compras.</output>
      )}
      <button type="submit" disabled={save.isPending} className={`mt-3 ${primary}`}>
        Guardar compra
      </button>
    </form>
  );
}
