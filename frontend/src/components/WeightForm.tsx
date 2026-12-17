import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useId, useState } from "react";
import { ApiError, changeWeight } from "../api/client";

function problem(error: Error): string {
  if (error instanceof ApiError) {
    if (error.code === "weight_looks_wrong") {
      return "Escribe el peso en libras, más de 0 y hasta 200, por ejemplo 1.20.";
    }
    if (error.code === "not_found") return "Este producto ya no existe.";
  }
  return "No se pudo guardar. Revisa tu conexión e inténtalo de nuevo.";
}

type Props = {
  productId: number;
  /** The weight now, to start the field with, if there is one. */
  weightLb?: string | null;
  /** Called after the weight is saved and the lists are asked to load again. */
  onSaved?: () => void;
};

/**
 * A field for the weight in pounds from the Amazon page. The weight is shared: saving it changes
 * Comprar and Precios for everyone, so both load again.
 */
export function WeightForm({ productId, weightLb, onSaved }: Props) {
  const queryClient = useQueryClient();
  const id = useId();
  const [weight, setWeight] = useState(weightLb ?? "");
  const [hint, setHint] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: () => changeWeight(productId, weight.trim().replace(/\s*(lb|lbs|libras?)$/i, "")),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["finds"] }),
        queryClient.invalidateQueries({ queryKey: ["price-checks"] }),
      ]);
      onSaved?.();
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (weight.includes(",")) {
      setHint("Usa punto para los decimales, por ejemplo 1.20.");
      return;
    }
    setHint(null);
    save.mutate();
  }

  return (
    <form onSubmit={submit} className="mt-3">
      <label htmlFor={id} className="block">
        Peso en libras, de la página de Amazon
        <input
          id={id}
          name="weight"
          inputMode="decimal"
          autoComplete="off"
          required
          value={weight}
          onChange={(event) => {
            setWeight(event.target.value);
            setHint(null);
            save.reset();
          }}
          className="mt-2 block min-h-11 w-full border border-line bg-panel px-3"
        />
      </label>
      {(hint ?? save.error) && (
        <p role="alert" className="mt-2">
          {hint ?? (save.error ? problem(save.error) : "")}
        </p>
      )}
      <button
        type="submit"
        disabled={save.isPending}
        className="mt-3 min-h-11 border border-line px-5 disabled:text-quiet"
      >
        Guardar peso
      </button>
    </form>
  );
}
