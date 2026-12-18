import { useQuery } from "@tanstack/react-query";
import { getSources, type Site } from "../api/client";
import { moment } from "../format";

function failed(site: Site): boolean {
  return site.last_run !== null && !site.last_run.ok;
}

/**
 * Names each site whose last read failed, and when its prices were last read well (requirement 7).
 * Says nothing while loading or if /sources fails: the list of finds matters more.
 */
export function SourcesNotice() {
  const sources = useQuery({ queryKey: ["sources"], queryFn: getSources });
  const broken = sources.data?.sites.filter(failed) ?? [];
  if (broken.length === 0) return null;

  return (
    <output className="mt-6 block rounded-panel border border-line bg-panel px-5 py-3 text-quiet">
      {broken.map((site) => (
        <span key={site.site} className="block py-1">
          {site.last_good_read === null
            ? `No se pudo leer ${site.site}, y todavía no hay precios buenos de ese sitio.`
            : `No se pudo leer ${site.site}. Últimos precios buenos: ${moment(site.last_good_read)}`}
        </span>
      ))}
    </output>
  );
}
