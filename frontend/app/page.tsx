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
    <div className="flex flex-col gap-16">
      <div className="grid gap-10 md:grid-cols-[12rem_1fr] md:gap-12">
        <aside aria-labelledby="fonds-title" className="order-2 md:order-1">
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

      <div className="grid gap-12 md:grid-cols-[2fr_1fr]">
        <section aria-labelledby="axes-title">
          <SectionHead
            id="axes-title"
            title={h.axes}
            aside={
              <Link href="/axes" className="text-sm text-brand-ink hover:underline">
                {t.common.actions.seeAll}
              </Link>
            }
          />
          <ol className="grid sm:grid-cols-2 sm:gap-x-8">
            {axes.data?.map((axe, i) => (
              <li key={axe.id} className="grid grid-cols-[3.5rem_1fr] border-b border-rule py-4">
                <p className="cote">AX·{String(i + 1).padStart(2, "0")}</p>
                <div className="min-w-0">
                <h3 className="font-sans text-base font-bold tracking-normal">
                  <Link href={`/axes/${axe.slug}`} className="hover:underline">
                    {axe.intitule}
                  </Link>
                </h3>
                <p className="mt-1 line-clamp-3 text-sm text-muted-foreground">{axe.description}</p>
                <p className="field-label mt-2 text-muted-foreground">{h.members(axe.nb_membres)}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>
        <section aria-labelledby="agenda-title">
          <SectionHead id="agenda-title" title={h.upcomingEvents} />
          <ul>
            {events.data?.results.length ? (
              events.data.results.map((e) => (
                <li key={e.id} className="grid grid-cols-[5.5rem_1fr] gap-x-3 border-b border-rule py-4">
                  <p className="cote">{dateFmt.format(new Date(e.date_debut))}</p>
                  <div className="min-w-0">
                  <p className="font-bold">
                    <Link href={`/evenements/${e.slug}`} className="hover:underline">
                      {e.titre}
                    </Link>
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {e.type_label}
                    {e.lieu && ` · ${e.lieu}`}
                  </p>
                  </div>
                </li>
              ))
            ) : (
              <li className="py-4 text-sm text-muted-foreground">{h.noEvents}</li>
            )}
          </ul>
        </section>
      </div>
    </div>
  );
}
