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
    // A group with a single value filters nothing, unless it is the active filter (to undo it).
    (k) => k !== "classement" && (facettes[k].length > 1 || (facettes[k].length === 1 && !!params[FACET_PARAM[k]])),
  );
  return (
    <div className="flex flex-col gap-6">
      {groups.map((key) => {
        const param = FACET_PARAM[key];
        return (
          <section key={key}>
            <h3 className="field-label border-b border-foreground pb-1.5">{f[key]}</h3>
            <ul>
              {facettes[key].map((v) => {
                const active = params[param] === v.valeur;
                const label = key === "langue" ? (t.documents.languages[v.valeur] ?? v.libelle) : v.libelle;
                return (
                  <li key={v.valeur}>
                    <Link
                      href={toggleHref(params, param, v.valeur)}
                      aria-current={active ? "true" : undefined}
                      className={`flex justify-between gap-2 border-b border-rule px-1 py-1.5 text-sm hover:bg-wash ${active ? "bg-brand font-bold text-on-brand hover:bg-brand" : ""}`}
                    >
                      <span className="min-w-0 leading-snug">{label}</span>
                      <span className={`font-mono text-xs ${active ? "" : "text-muted-foreground"}`}>{v.nombre}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
