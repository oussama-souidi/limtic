import type { Metadata } from "next";
import { Search } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { FilterSelect } from "@/components/site/filter-select";
import { PageHeader } from "@/components/site/page-header";
import { Pager } from "@/components/site/pager";
import { PublicationItem } from "@/components/site/publication-item";
import { api } from "@/lib/api/server";
import { publicationTypes } from "@/lib/labels";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.common.nav.publications };
const PAGE_SIZE = 20;
const YEARS = Array.from({ length: 8 }, (_, i) => String(new Date().getFullYear() - i));

type Query = { q?: string; type?: string; annee?: string; axe?: string; ordering?: string; page?: string };

export default async function PublicationsPage({ searchParams }: PageProps<"/publications">) {
  const sp = (await searchParams) as Query;
  const page = Number(sp.page ?? 1);
  const p = t.public.publications;
  const [pubs, axes] = await Promise.all([
    api.GET("/api/publications/", {
      params: {
        query: {
          search: sp.q,
          type: sp.type as never,
          annee: sp.annee ? Number(sp.annee) : undefined,
          axe: sp.axe,
          ordering: sp.ordering ?? "-annee",
          page,
          page_size: PAGE_SIZE,
        },
      },
    }),
    api.GET("/api/axes/"),
  ]);
  const list = pubs.data;
  // Same filters as the list (§3.5): the export endpoints accept the list's query parameters.
  const filters = new URLSearchParams(
    Object.entries({ search: sp.q, type: sp.type, annee: sp.annee, axe: sp.axe, ordering: sp.ordering })
      .filter((e): e is [string, string] => Boolean(e[1])),
  ).toString();

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={p.title} description={list ? p.count(list.count) : undefined} />
      <div className="-mt-3 flex flex-wrap gap-2">
        <a href={`/api/publications/export/bibtex/?${filters}`} download className={buttonVariants({ variant: "outline", size: "sm" })}>
          {p.exportBibtex}
        </a>
        <a href={`/api/publications/export/csv/?${filters}`} download className={buttonVariants({ variant: "outline", size: "sm" })}>
          {p.exportCsv}
        </a>
      </div>
      <form className="flex flex-wrap items-center gap-2" role="search">
        <label className="relative min-w-56 flex-1">
          <span className="sr-only">{t.common.actions.search}</span>
          <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input name="q" defaultValue={sp.q} placeholder={p.searchPlaceholder} className="h-9 pl-8" />
        </label>
        <FilterSelect name="type" label="Type" value={sp.type} options={publicationTypes} allLabel={p.allTypes} />
        <FilterSelect name="annee" label="Année" value={sp.annee} options={YEARS.map((y) => [y, y] as const)} allLabel={p.allYears} />
        <FilterSelect
          name="axe"
          label="Axe"
          value={sp.axe}
          options={(axes.data ?? []).map((a) => [a.slug, a.intitule] as const)}
          allLabel={t.public.researchers.allAxes}
        />
        <FilterSelect
          name="ordering"
          label="Tri"
          value={sp.ordering}
          options={[["annee", p.sort.oldest], ["-citations", p.sort.cited]] as const}
          allLabel={p.sort.recent}
        />
        <Button type="submit" size="lg">{t.common.actions.filter}</Button>
      </form>
      {list?.results.length ? (
        <section aria-labelledby="liste-publications">
          <h2 id="liste-publications" className="sr-only">{p.listHeading}</h2>
          <div className="border-t border-foreground">{list.results.map((x) => <PublicationItem key={x.id} pub={x} />)}</div>
        </section>
      ) : (
        <p className="py-12 text-center text-muted-foreground">{t.common.states.empty}</p>
      )}
      {list && <Pager page={page} pageSize={PAGE_SIZE} count={list.count} params={sp} />}
    </div>
  );
}
