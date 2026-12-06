import type { Metadata } from "next";
import { Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { FilterSelect } from "@/components/site/filter-select";
import { MemberCard } from "@/components/site/member-card";
import { PageHeader } from "@/components/site/page-header";
import { Pager } from "@/components/site/pager";
import { SectionHead } from "@/components/site/section-head";
import { api } from "@/lib/api/server";
import { categories, grades } from "@/lib/labels";
import type { Membre } from "@/lib/api/types";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.common.nav.researchers };
// The whole lab fits on one page (about 30 people): it is shown grouped by category.
const PAGE_SIZE = 100;
const GROUP_ORDER = ["ENSEIGNANT_CHERCHEUR", "CADRE_ASSIMILE", "DOCTORANT", "MASTERIEN"];
const GRADE_ORDER = ["PES", "MC", "MT", "MA", "TECHNOLOGUE", "ASSISTANT_TECHNOLOGUE", "ASSISTANT", "AUTRE"];

type Query = { q?: string; categorie?: string; axe?: string; grade?: string; page?: string };

export default async function ResearchersPage({ searchParams }: PageProps<"/chercheurs">) {
  const sp = (await searchParams) as Query;
  const page = Number(sp.page ?? 1);
  const [membres, axes] = await Promise.all([
    api.GET("/api/membres/", {
      params: {
        query: {
          search: sp.q,
          categorie: sp.categorie as never,
          axe: sp.axe,
          grade: sp.grade as never,
          statut: "ACTIF" as never,
          page,
          page_size: PAGE_SIZE,
        },
      },
    }),
    api.GET("/api/axes/"),
  ]);
  const r = t.public.researchers;
  const list = membres.data;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={r.title} description={list ? r.count(list.count) : undefined} />
      <form className="flex flex-wrap items-center gap-2" role="search">
        <label className="relative flex-1 min-w-56">
          <span className="sr-only">{t.common.actions.search}</span>
          <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input name="q" defaultValue={sp.q} placeholder={r.searchPlaceholder} className="h-9 pl-8" />
        </label>
        <FilterSelect name="categorie" label="Catégorie" value={sp.categorie} options={categories} allLabel={r.allCategories} />
        <FilterSelect name="grade" label="Grade" value={sp.grade} options={grades} allLabel={r.allGrades} />
        <FilterSelect
          name="axe"
          label="Axe"
          value={sp.axe}
          options={(axes.data ?? []).map((a) => [a.slug, a.intitule] as const)}
          allLabel={r.allAxes}
        />
        <Button type="submit" size="lg">{t.common.actions.filter}</Button>
      </form>
      {list?.results.length ? (
        GROUP_ORDER.map((cat) => {
          const people = list.results.filter((m) => m.categorie === cat).sort(byRank);
          if (!people.length) return null;
          const label = categories.find(([k]) => k === cat)?.[1] ?? cat;
          return (
            <section key={cat} aria-labelledby={`cat-${cat}`}>
              <SectionHead id={`cat-${cat}`} title={`${label} (${people.length})`} />
              <div className="grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3">
                {people.map((m) => <MemberCard key={m.id} m={m} />)}
              </div>
            </section>
          );
        })
      ) : (
        <p className="py-12 text-center text-muted-foreground">{t.common.states.empty}</p>
      )}
      {list && <Pager page={page} pageSize={PAGE_SIZE} count={list.count} params={sp} />}
    </div>
  );
}

/** Director first, then by grade, then by name. */
function byRank(a: Membre, b: Membre) {
  const rank = (m: Membre) => (m.est_directeur ? -1 : GRADE_ORDER.indexOf(m.grade ?? "AUTRE"));
  return rank(a) - rank(b) || a.nom.localeCompare(b.nom, "fr");
}
