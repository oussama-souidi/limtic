import Link from "next/link";
import { ArrowRight, CalendarDays, MapPin } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { PublicationItem } from "@/components/site/publication-item";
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

  return (
    <div className="flex flex-col gap-14">
      <section className="grid gap-8 pt-4 md:grid-cols-[3fr_2fr] md:items-end">
        <div>
          <p className="text-sm font-medium uppercase tracking-wider text-primary">
            {t.common.labName} · ISI
          </p>
          <h1 className="mt-3 text-4xl font-semibold leading-tight md:text-5xl">{h.title}</h1>
          <p className="mt-4 max-w-prose text-lg text-muted-foreground">{h.intro}</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/publications" className={buttonVariants({ size: "lg" })}>
              {t.common.nav.publications} <ArrowRight />
            </Link>
            <Link href="/chercheurs" className={buttonVariants({ size: "lg", variant: "outline" })}>
              {t.common.nav.researchers}
            </Link>
          </div>
        </div>
        {s && (
          <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border bg-border">
            {(
              [
                [s.chercheurs, h.stats.chercheurs],
                [s.doctorants, h.stats.doctorants],
                [s.publications, h.stats.publications],
                [s.axes, h.stats.axes],
              ] as const
            ).map(([value, label]) => (
              <div key={label} className="bg-card p-5">
                <dd className="font-heading text-3xl font-semibold text-primary">{value}</dd>
                <dt className="mt-1 text-sm text-muted-foreground">{label}</dt>
              </div>
            ))}
          </dl>
        )}
      </section>

      <section aria-labelledby="axes-title">
        <h2 id="axes-title" className="text-2xl font-semibold">{h.axes}</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {axes.data?.map((axe) => (
            <div key={axe.id} className="rounded-lg border bg-card p-5">
              <h3 className="font-sans text-base font-semibold">{axe.intitule}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{axe.description}</p>
              <p className="mt-3 text-xs text-muted-foreground">{h.members(axe.nb_membres)}</p>
            </div>
          ))}
        </div>
      </section>

      <div className="grid gap-10 md:grid-cols-[2fr_1fr]">
        <section aria-labelledby="pubs-title">
          <div className="flex items-baseline justify-between">
            <h2 id="pubs-title" className="text-2xl font-semibold">{h.latestPublications}</h2>
            <Link href="/publications" className="text-sm text-primary hover:underline">
              {t.common.actions.seeAll}
            </Link>
          </div>
          <div className="mt-2 divide-y">
            {pubs.data?.results.map((p) => <PublicationItem key={p.id} pub={p} />)}
          </div>
        </section>
        <section aria-labelledby="agenda-title">
          <h2 id="agenda-title" className="text-2xl font-semibold">{h.upcomingEvents}</h2>
          <ul className="mt-4 flex flex-col gap-3">
            {events.data?.results.length ? (
              events.data.results.map((e) => (
                <li key={e.id} className="rounded-lg border bg-card p-4">
                  <p className="text-xs font-medium uppercase text-primary">{e.type_label}</p>
                  <p className="mt-1 font-medium">{e.titre}</p>
                  <p className="mt-2 flex items-center gap-1.5 text-sm text-muted-foreground">
                    <CalendarDays className="size-4" /> {dateFmt.format(new Date(e.date_debut))}
                  </p>
                  {e.lieu && (
                    <p className="flex items-center gap-1.5 text-sm text-muted-foreground">
                      <MapPin className="size-4" /> {e.lieu}
                    </p>
                  )}
                </li>
              ))
            ) : (
              <li className="text-sm text-muted-foreground">{h.noEvents}</li>
            )}
          </ul>
        </section>
      </div>
    </div>
  );
}
