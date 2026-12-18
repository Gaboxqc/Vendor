import { useQuery } from "@tanstack/react-query";
import { getHealth } from "../api/client";
import { title } from "../ui";

/** Shows whether the API and the database answer. The first page, until the real screens arrive. */
export function HealthPage() {
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth });

  let message: string;
  let database: string | null = null;
  if (health.isPending) {
    message = "Consultando el servidor…";
  } else if (health.isError) {
    message = "No se pudo contactar el servidor.";
  } else {
    message = `El servidor responde: ${health.data.status}`;
    database =
      health.data.database === "ok"
        ? "La base de datos responde."
        : "La base de datos no responde.";
  }

  return (
    <main className="mx-auto max-w-2xl px-4 py-10">
      <h1 className={title}>Vendor</h1>
      <output className="mt-8 block border-y border-line py-4">
        {message}
        {database && <span className="mt-2 block">{database}</span>}
      </output>
      <p className="mt-4 text-quiet">Estado de la API</p>
    </main>
  );
}
