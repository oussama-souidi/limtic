import { CalendarPlus } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/site/page-header";
import { SectionHead } from "@/components/site/section-head";
import type { Evenement } from "@/components/documents/types";
import { formatDate } from "@/components/events/format";
import { api } from "@/lib/api/server";
import { mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.events.title };
// Event status depends on today's date: render on each request, never at build time.
export const dynamic = "force-dynamic";

function EventCard({ ev }: { ev: Evenement }) {
  return (
    <article className="grid gap-x-6 gap-y-2 border-b border-rule py-5 md:grid-cols-[9.5rem_1fr_auto]">
      <p className="cote">
        {formatDate(ev.date_debut)}
        <span className="block font-sans text-xs font-normal text-muted-foreground">{ev.type_label}</span>
      </p>
      <div className="flex min-w-0 flex-col gap-1">
        <h3 className="font-sans text-lg leading-snug font-bold tracking-normal">
          <Link href={`/evenements/${ev.slug}`} className="hover:underline">
            {ev.titre}
          </Link>
        </h3>
        <p className="flex flex-wrap items-center gap-x-6 gap-y-1 text-sm text-muted-foreground">
          {ev.lieu && (
            <span>
              <span className="field-label mr-1.5 text-foreground">{t.events.place}</span>
              {ev.lieu}
            </span>
          )}
          <span className="font-display border-2 border-input px-1.5 py-px text-[0.6875rem] leading-4 font-medium tracking-[0.08em] text-muted-foreground uppercase">
            {t.events.status[ev.statut]}
          </span>
        </p>
      </div>
      {ev.image && (
        // eslint-disable-next-line @next/next/no-img-element -- media served by Caddy
        <img src={mediaUrl(ev.image)} alt="" className="hidden size-24 object-cover grayscale md:block" />
      )}
    </article>
  );
}

export default async function EventsPage() {
  const [upcoming, past] = await Promise.all([
    api.GET("/api/evenements/", { params: { query: { a_venir: true, ordering: "date_debut", page_size: 50 } } }),
    api.GET("/api/evenements/", { params: { query: { a_venir: false, ordering: "-date_debut", page_size: 50 } } }),
  ]);
  const e = t.events;
  const section = (title: string, list: Evenement[] | undefined, empty: string) => (
    <section>
      <SectionHead title={title} />
      {list?.length ? list.map((ev) => <EventCard key={ev.id} ev={ev} />) : <p className="border-b border-rule py-4 text-muted-foreground">{empty}</p>}
    </section>
  );
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title={e.title} description={e.description}>
        <a href="/api/evenements/agenda/" title={e.subscribeHint} className="inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
          <CalendarPlus aria-hidden className="size-4" /> {e.subscribe}
        </a>
      </PageHeader>
      {section(e.upcoming, upcoming.data?.results, e.noUpcoming)}
      {section(e.past, past.data?.results, e.noPast)}
    </div>
  );
}
