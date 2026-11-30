import Link from "next/link";
import { t } from "@/messages/fr";
import type { SearchResponse } from "./types";

type Params = Record<string, string | undefined>;
const FACET_PARAM = { type: "type", annee: "annee", langue: "langue", axe: "axe", auteur: "membre", classement: "classement" } as const;

function toggleHref(params: Params, key: string, value: string) {
  const next: Params = { ...params, page: undefined, [key]: params[key] === value ? undefined : value };
  const q = new URLSearchParams(Object.entries(next).filter(([, v]) => v) as [string, string][]);
  return `/recherche?${q}`;
}

/** Facets with counts, as links (works without JS). Counts come from Django after the
 * visibility filter. */
export function Facets({ facettes, params }: { facettes: SearchResponse["facettes"]; params: Params }) {
  const f = t.documents.search.facets;
  const groups = (Object.keys(FACET_PARAM) as (keyof typeof FACET_PARAM)[]).filter(
    (k) => k !== "classement" && facettes[k].length > 0,
  );
  return (
    <div className="flex flex-col gap-2">
      {groups.map((key) => {
        const param = FACET_PARAM[key];
        return (
          <details key={key} open className="rounded-lg border px-3 py-2">
            <summary className="cursor-pointer text-sm font-medium">{f[key]}</summary>
            <ul className="mt-2 flex flex-col gap-1">
              {facettes[key].map((v) => {
                const active = params[param] === v.valeur;
                const label = key === "langue" ? (t.documents.languages[v.valeur] ?? v.libelle) : v.libelle;
                return (
                  <li key={v.valeur}>
                    <Link
                      href={toggleHref(params, param, v.valeur)}
                      aria-current={active ? "true" : undefined}
                      className={`flex justify-between gap-2 rounded px-1 text-sm hover:bg-muted ${active ? "font-semibold text-primary" : ""}`}
                    >
                      <span className="truncate">{label}</span>
                      <span className="text-muted-foreground">{v.nombre}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </details>
        );
      })}
    </div>
  );
}
