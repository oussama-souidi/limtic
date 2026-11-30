import type { Metadata } from "next";
import Link from "next/link";
import { Button, buttonVariants } from "@/components/ui/button";
import { FilterSelect } from "@/components/site/filter-select";
import { PageHeader } from "@/components/site/page-header";
import { Pager } from "@/components/site/pager";
import { Facets } from "@/components/documents/facets";
import { FacetsSheet } from "@/components/documents/facets-sheet";
import { ResultItem } from "@/components/documents/result-item";
import { SearchBox } from "@/components/documents/search-box";
import { sessionHeaders } from "@/components/documents/session";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.documents.search.title };

type Query = {
  q?: string;
  mode?: string;
  type?: string;
  annee?: string;
  axe?: string;
  langue?: string;
  membre?: string;
  sort?: string;
  page?: string;
  page_size?: string;
};
const FILTERS = ["type", "annee", "axe", "langue", "membre"] as const;

export default async function SearchPage({ searchParams }: PageProps<"/recherche">) {
  const sp = (await searchParams) as Query;
  const s = t.documents.search;
  const page = Math.max(1, Number(sp.page ?? 1) || 1);
  const pageSize = [10, 20, 50].includes(Number(sp.page_size)) ? Number(sp.page_size) : 20;
  const { data } = await api.GET("/api/search/", {
    params: {
      query: {
        q: sp.q ?? "",
        mode: "lexical",
        type: sp.type,
        annee: sp.annee,
        axe: sp.axe,
        langue: sp.langue,
        membre: sp.membre,
        sort: sp.sort,
        page,
        page_size: pageSize,
      },
    },
    headers: await sessionHeaders(),
  });
  const hasFilters = FILTERS.some((k) => sp[k]);
  const facets = data && <Facets facettes={data.facettes} params={sp} />;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={s.title} description={s.description} />
      <form className="flex flex-col gap-2" role="search" action="/recherche">
        <div className="flex flex-wrap items-center gap-2">
          <SearchBox key={sp.q} defaultValue={sp.q} />
          <label className="flex flex-col text-sm">
            <span className="sr-only">{s.mode}</span>
            <select
              name="mode"
              defaultValue="lexical"
              className="h-9 rounded-lg border border-input bg-background px-2.5 text-sm"
            >
              <option value="lexical">{s.modes.lexical}</option>
              <option value="semantic" disabled>
                {s.modes.semantic}
              </option>
              <option value="hybrid" disabled>
                {s.modes.hybrid}
              </option>
            </select>
          </label>
          <FilterSelect
            name="sort"
            label={s.sort}
            value={sp.sort}
            options={[["-annee", s.sorts.year], ["titre", s.sorts.title]] as const}
            allLabel={s.sorts.relevance}
          />
          <FilterSelect
            name="page_size"
            label={s.perPage}
            value={sp.page_size}
            options={[["10", "10"], ["50", "50"]] as const}
            allLabel="20"
          />
          {FILTERS.map((k) => sp[k] && <input key={k} type="hidden" name={k} value={sp[k]} />)}
          <Button type="submit" size="lg">
            {t.common.actions.search}
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">{s.syntaxHelp}</p>
      </form>

      <div className="grid gap-8 md:grid-cols-[15rem_1fr]">
        <aside className="hidden flex-col gap-3 md:flex" aria-label={s.filters}>
          {hasFilters && (
            <Link href={`/recherche?q=${encodeURIComponent(sp.q ?? "")}`} className="text-sm text-primary hover:underline">
              {s.clearFilters}
            </Link>
          )}
          {facets}
        </aside>
        <section aria-live="polite" className="min-w-0">
          {!data ? (
            <p className="py-12 text-center text-muted-foreground">{t.common.states.error}</p>
          ) : (
            <>
              <div className="flex items-center justify-between gap-2 border-b pb-3">
                <p className="text-sm text-muted-foreground">{s.count(data.count, data.duree_ms)}</p>
                <FacetsSheet>{facets}</FacetsSheet>
              </div>
              {data.suggestion && (
                <p className="mt-3 text-sm">
                  {s.didYouMean}{" "}
                  <Link href={`/recherche?q=${encodeURIComponent(data.suggestion)}`} className="font-medium text-primary hover:underline">
                    {data.suggestion}
                  </Link>{" "}
                  ?
                </p>
              )}
              {data.relaxed && data.count > 0 && <p className="mt-3 text-sm text-muted-foreground">{s.relaxed}</p>}
              {data.fuzzy && data.count > 0 && <p className="mt-3 text-sm text-muted-foreground">{s.fuzzy}</p>}
              {data.results.length > 0 ? (
                <div className="divide-y">
                  {data.results.map((hit) => (
                    <ResultItem key={hit.document.id} hit={hit} />
                  ))}
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3 py-12 text-center">
                  <p className="font-medium">{s.noResult}</p>
                  <ul className="text-sm text-muted-foreground">
                    {s.noResultTips.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                  <Link href="/thematiques" className={buttonVariants({ variant: "outline" })}>
                    {s.exploreThemes}
                  </Link>
                </div>
              )}
              <Pager page={page} pageSize={pageSize} count={data.count} params={sp} />
            </>
          )}
        </section>
      </div>
    </div>
  );
}
