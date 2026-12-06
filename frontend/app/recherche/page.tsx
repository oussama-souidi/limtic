import type { Metadata } from "next";
import Link from "next/link";
import { Fragment } from "react";
import { ArrowRight, Search } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { FilterSelect } from "@/components/site/filter-select";
import { PageHeader } from "@/components/site/page-header";
import { Pager } from "@/components/site/pager";
import { Facets } from "@/components/documents/facets";
import { FacetsSheet } from "@/components/documents/facets-sheet";
import { Experts } from "@/components/documents/experts";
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
  const settings = api.GET("/api/parametres/");
  const { data } = await api.GET("/api/search/", {
    params: {
      query: {
        q: sp.q ?? "",
        mode: sp.mode,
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
  // First page of a real query only: the strip would repeat on every page otherwise.
  const experts = sp.q?.trim() && page === 1
    ? (await api.GET("/api/search/experts/", { params: { query: { q: sp.q } }, headers: await sessionHeaders() })).data
    : undefined;
  const hasFilters = FILTERS.some((k) => sp[k]);
  const facets = data && <Facets facettes={data.facettes} params={sp} />;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={s.title} description={s.description} />
      {(await settings).data?.qa_active && (
        <Link href="/questions" className="-mt-3 self-start text-sm text-brand-ink hover:underline">
          {t.documents.qa.link} →
        </Link>
      )}
      <form className="flex flex-col gap-2" role="search" action="/recherche">
        {/* Catalogue query bar, same as the home page; the search mode lives inside it. */}
        <div className="flex h-16 items-stretch border-2 border-foreground">
          <label htmlFor="q" className="field-label flex items-center bg-brand px-2.5 text-xs text-on-brand sm:px-4">
            <Search aria-hidden className="size-5 sm:hidden" />
            <span className="max-sm:sr-only">{t.common.actions.search}</span>
          </label>
          <SearchBox key={sp.q} id="q" defaultValue={sp.q} />
          <label className="flex w-24 shrink-0 border-l border-foreground sm:w-auto">
            <span className="sr-only">{s.mode}</span>
            <select
              name="mode"
              defaultValue={sp.mode ?? "hybrid"}
              className="font-display h-full w-full bg-background pl-2 text-xs sm:pl-4 sm:text-sm font-medium outline-none focus-visible:bg-wash sm:pl-4"
            >
              <option value="hybrid">{s.modes.hybrid}</option>
              <option value="lexical">{s.modes.lexical}</option>
              <option value="semantic">{s.modes.semantic}</option>
            </select>
          </label>
          <button
            type="submit"
            aria-label={t.common.actions.search}
            className="grid w-12 place-items-center border-l-2 border-foreground bg-foreground text-background hover:bg-brand hover:text-on-brand focus-visible:bg-brand focus-visible:text-on-brand focus-visible:outline-none sm:w-16"
          >
            <ArrowRight aria-hidden className="size-6" />
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="grid w-full grid-cols-2 gap-2 sm:flex sm:w-auto">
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
          </div>
          {FILTERS.map((k) => sp[k] && <input key={k} type="hidden" name={k} value={sp[k]} />)}
        </div>
        <p className="text-xs text-muted-foreground">{s.syntaxHelp}</p>
      </form>

      <div className="grid gap-8 md:grid-cols-[15rem_1fr]">
        <aside className="hidden flex-col gap-3 md:flex" aria-label={s.filters}>
          <h2 className="sr-only">{s.filters}</h2>
          {hasFilters && (
            <Link href={`/recherche?q=${encodeURIComponent(sp.q ?? "")}`} className="text-sm text-brand-ink hover:underline">
              {s.clearFilters}
            </Link>
          )}
          {facets}
        </aside>
        <section aria-live="polite" className="min-w-0">
          <h2 className="sr-only">{s.resultsHeading}</h2>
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
                  <Link href={`/recherche?q=${encodeURIComponent(data.suggestion)}`} className="font-medium text-brand-ink hover:underline">
                    {data.suggestion}
                  </Link>{" "}
                  ?
                </p>
              )}
              {sp.q && data.count > 0 && (
                <p className="mt-3 text-xs text-muted-foreground">{s.modeUsed[data.mode]}</p>
              )}
              {data.relaxed && data.count > 0 && <p className="mt-3 text-sm text-muted-foreground">{s.relaxed}</p>}
              {data.fuzzy && data.count > 0 && <p className="mt-3 text-sm text-muted-foreground">{s.fuzzy}</p>}
              {data.results.length > 0 ? (
                <div className="border-t border-foreground">
                  {data.results.map((hit, i) => (
                    <Fragment key={hit.document.id}>
                      {hit.apparente && (i === 0 || !data.results[i - 1].apparente) && (
                        <div className="border-b border-foreground bg-wash px-3 py-2">
                          <h3 className="field-label">{s.related}</h3>
                          <p className="text-xs text-muted-foreground">{s.relatedHelp}</p>
                        </div>
                      )}
                      <ResultItem hit={hit} />
                      {/* Experts after the first results: the documents answer the query first. */}
                      {i === Math.min(2, data.results.length - 1) && experts && experts.length > 0 && <Experts experts={experts.slice(0, 4)} />}
                    </Fragment>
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
