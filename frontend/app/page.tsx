import Link from "next/link";
import { ArrowRight, Search } from "lucide-react";
import { PublicationItem } from "@/components/site/publication-item";
import { SectionHead } from "@/components/site/section-head";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

const dateFmt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeZone: "Africa/Tunis" });

export default async function HomePage() {
  const [stats, pubs, events, axes] = await Promise.all([
    api.GET("/api/stats/"),
    api.GET("/api/publications/", { params: { query: { page_size: 5, ordering: "-annee" } } }),
    api.GET("/api/evenements/", {
      params: { query: { a_venir: true, ordering: "date_debut", page_size: 3 } },
    }),
    api.GET("/api/axes/"),
  ]);
  const h = t.public.home;
  const s = stats.data;
  const holdings = s
    ? ([
        ["CH", s.chercheurs, h.holdingsItems.chercheurs, "/chercheurs?categorie=ENSEIGNANT_CHERCHEUR"],
        ["DO", s.doctorants, h.holdingsItems.doctorants, "/chercheurs?categorie=DOCTORANT"],
        ["MA", s.masteriens, h.holdingsItems.masteriens, "/chercheurs?categorie=MASTERIEN"],
        ["PU", s.publications, h.holdingsItems.publications, "/publications"],
        ["AX", s.axes, h.holdingsItems.axes, "/axes"],
      ] as const)
    : [];

  return (
    <div>
      <div className="grid gap-10 md:grid-cols-[14rem_1fr] md:gap-12">
        <aside className="order-2 flex flex-col gap-10 md:order-1">
          <section aria-labelledby="fonds-title">
          <h2 id="fonds-title" className="field-label text-muted-foreground">
            {h.holdings}
          </h2>
          <ol className="mt-3 border-t border-rule">
            {holdings.map(([code, n, label, href]) => (
              <li key={code} className="border-b border-rule">
                <Link href={href} className="flex items-baseline gap-3 py-2 hover:bg-wash">
                  <span className="cote w-6">{code}</span>
                  <span className="font-display text-lg font-medium tabular-nums">{n}</span>
                  <span className="text-sm text-muted-foreground">{label}</span>
                </Link>
              </li>
            ))}
          </ol>
          </section>

          <section aria-labelledby="agenda-title">
            <SideHead id="agenda-title" title={h.upcomingEvents} href="/evenements" />
            <ul className="mt-3 border-t border-rule">
              {events.data?.results.length ? (
                events.data.results.map((e) => (
                  <li key={e.id} className="border-b border-rule">
                    <Link href={`/evenements/${e.slug}`} className="group block py-3 hover:bg-wash">
                      <span className="cote block">{dateFmt.format(new Date(e.date_debut))}</span>
                      <span className="mt-1 block text-sm font-bold group-hover:underline">{e.titre}</span>
                      <span className="mt-0.5 block text-xs text-muted-foreground">
                        {e.type_label}
                        {e.lieu && ` · ${e.lieu}`}
                      </span>
                    </Link>
                  </li>
                ))
              ) : (
                <li className="border-b border-rule py-3 text-sm text-muted-foreground">{h.noEvents}</li>
              )}
            </ul>
          </section>

          <section aria-labelledby="axes-title">
            <SideHead id="axes-title" title={h.axes} href="/axes" />
            <ol className="mt-3 border-t border-rule">
              {axes.data?.map((axe, i) => (
                <li key={axe.id} className="border-b border-rule">
                  <Link href={`/axes/${axe.slug}`} className="group grid grid-cols-[3.25rem_1fr] py-3 hover:bg-wash">
                    <span className="cote">AX·{String(i + 1).padStart(2, "0")}</span>
                    <span className="min-w-0">
                      <span className="block text-sm font-bold group-hover:underline">{axe.intitule}</span>
                      <span className="mt-0.5 block text-xs text-muted-foreground">{h.members(axe.nb_membres)}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ol>
          </section>
        </aside>

        <div className="order-1 min-w-0 md:order-2">
          <h1 className="font-display max-w-3xl text-3xl leading-tight font-medium md:text-[2.5rem]">
            {h.title}
          </h1>
          <p className="mt-3 max-w-[65ch] text-muted-foreground">{h.intro}</p>

          <form action="/recherche" role="search" className="mt-8 flex h-16 items-stretch border-2 border-foreground">
            <label
              htmlFor="home-q"
              className="field-label flex items-center bg-brand px-3 text-xs text-on-brand sm:px-4"
            >
              <Search aria-hidden className="size-5 sm:hidden" />
              <span className="max-sm:sr-only">{h.query}</span>
            </label>
            <input
              id="home-q"
              name="q"
              type="search"
              placeholder={h.queryPlaceholder}
              className="min-w-0 flex-1 bg-transparent px-3 text-base outline-none sm:px-5 sm:text-lg placeholder:text-muted-foreground focus-visible:bg-wash"
            />
            <button
              type="submit"
              aria-label={h.querySubmit}
              className="grid w-14 place-items-center border-l-2 border-foreground bg-foreground text-background hover:bg-brand hover:text-on-brand focus-visible:bg-brand focus-visible:text-on-brand focus-visible:outline-none sm:w-16"
            >
              <ArrowRight aria-hidden className="size-6" />
            </button>
          </form>
          <p className="mt-2.5 text-sm text-muted-foreground">
            {h.queryHint}{" "}
            <code className="font-mono text-[0.8125rem]">{h.queryExample}</code>
          </p>

          <section aria-labelledby="pubs-title" className="mt-12">
            <SectionHead
              id="pubs-title"
              title={h.latestPublications}
              aside={
                <Link href="/publications" className="text-sm text-brand-ink hover:underline">
                  {t.common.actions.seeAll}
                </Link>
              }
            />
            <div>{pubs.data?.results.map((p) => <PublicationItem key={p.id} pub={p} />)}</div>
          </section>
        </div>
      </div>

    </div>
  );
}

/** Small-caps heading for the sidebar lists, with a "see all" link. */
function SideHead({ id, title, href }: { id: string; title: string; href: string }) {
  return (
    <div className="flex items-baseline justify-between gap-3">
      <h2 id={id} className="field-label text-muted-foreground">{title}</h2>
      <Link href={href} className="text-xs text-brand-ink hover:underline">{t.common.actions.seeAll}</Link>
    </div>
  );
}
