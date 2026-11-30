import type { Metadata } from "next";
import Link from "next/link";
import { CalendarDays, MapPin } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { PageHeader } from "@/components/site/page-header";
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
    <article className="flex gap-4 rounded-xl border p-4">
      {ev.image && (
        // eslint-disable-next-line @next/next/no-img-element -- media served by Caddy
        <img src={mediaUrl(ev.image)} alt="" className="hidden size-24 shrink-0 rounded-lg object-cover sm:block" />
      )}
      <div className="flex min-w-0 flex-col gap-1">
        <div className="flex flex-wrap gap-2">
          <Badge variant="secondary">{ev.type_label}</Badge>
          <Badge variant="outline">{t.events.status[ev.statut]}</Badge>
        </div>
        <h3 className="font-medium">
          <Link href={`/evenements/${ev.slug}`} className="text-primary hover:underline">
            {ev.titre}
          </Link>
        </h3>
        <p className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <CalendarDays className="size-4" /> {formatDate(ev.date_debut)}
          </span>
          {ev.lieu && (
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-4" /> {ev.lieu}
            </span>
          )}
        </p>
      </div>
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
    <section className="flex flex-col gap-3">
      <h2 className="text-xl font-semibold">{title}</h2>
      {list?.length ? list.map((ev) => <EventCard key={ev.id} ev={ev} />) : <p className="text-muted-foreground">{empty}</p>}
    </section>
  );
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title={e.title} description={e.description} />
      {section(e.upcoming, upcoming.data?.results, e.noUpcoming)}
      {section(e.past, past.data?.results, e.noPast)}
    </div>
  );
}
