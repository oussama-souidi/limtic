import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, CalendarDays, CalendarPlus, FileDown, MapPin } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { formatDate } from "@/components/events/format";
import { api } from "@/lib/api/server";
import { mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

async function getEvent(slug: string) {
  const { data } = await api.GET("/api/evenements/{slug}/", { params: { path: { slug } } });
  return data;
}

export async function generateMetadata({ params }: PageProps<"/evenements/[slug]">): Promise<Metadata> {
  const ev = await getEvent((await params).slug);
  return { title: ev?.titre ?? t.events.title };
}

const prose = "flex flex-col gap-3 leading-relaxed [&_a]:text-brand-ink [&_a]:underline [&_h2]:text-lg [&_h2]:font-semibold [&_h3]:font-semibold [&_ol]:list-decimal [&_ol]:pl-6 [&_ul]:list-disc [&_ul]:pl-6 [&_blockquote]:border-l-2 [&_blockquote]:pl-3";

export default async function EventPage({ params }: PageProps<"/evenements/[slug]">) {
  const ev = await getEvent((await params).slug);
  if (!ev) notFound();
  const e = t.events;
  return (
    <article className="flex flex-col gap-8">
      <Link href="/evenements" className="inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
        <ArrowLeft className="size-4" /> {e.back}
      </Link>
      <header className="flex flex-col gap-3 border-b pb-6">
        <div className="flex flex-wrap gap-2">
          <Badge variant="secondary">{ev.type_label}</Badge>
          <Badge variant="outline">{e.status[ev.statut]}</Badge>
        </div>
        <h1 className="text-3xl font-semibold">{ev.titre}</h1>
        <p className="flex flex-wrap items-center gap-4 text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <CalendarDays className="size-4" /> {formatDate(ev.date_debut, true)}
            {ev.date_fin && ` — ${formatDate(ev.date_fin, true)}`}
          </span>
          {ev.lieu && (
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-4" /> {ev.lieu}
            </span>
          )}
        </p>
        <a href={`/api/evenements/${ev.slug}/ics/`} className="mt-3 inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
          <CalendarPlus aria-hidden className="size-4" /> {e.addToCalendar}
        </a>
      </header>
      {ev.image && (
        // eslint-disable-next-line @next/next/no-img-element -- media served by Caddy
        <img src={mediaUrl(ev.image)} alt="" className="max-h-96 w-full object-cover" />
      )}
      {/* Rich text is sanitized by Django (allow-list) when saved. */}
      {ev.description && <div className={prose} dangerouslySetInnerHTML={{ __html: ev.description }} />}

      {ev.intervenants.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold">{e.speakers}</h2>
          <ul className="grid gap-3 sm:grid-cols-2">
            {ev.intervenants.map((i) => (
              <li key={i.id} className="border-b border-rule py-3">
                <p className="font-medium">{i.nom}</p>
                {i.affiliation && <p className="text-sm text-muted-foreground">{i.affiliation}</p>}
                {i.titre_intervention && <p className="mt-1 text-sm italic">{i.titre_intervention}</p>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {(ev.programme || ev.programme_pdf) && (
        <section className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold">{e.programme}</h2>
          {ev.programme && <div className={prose} dangerouslySetInnerHTML={{ __html: ev.programme }} />}
          {ev.programme_pdf && (
            <a href={mediaUrl(ev.programme_pdf)} className="inline-flex items-center gap-1 text-brand-ink hover:underline">
              <FileDown className="size-4" /> {e.programmePdf}
            </a>
          )}
        </section>
      )}

      {ev.photos.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold">{e.gallery}</h2>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
            {ev.photos.map((p) => (
              <figure key={p.id} className="flex flex-col gap-1">
                <a href={mediaUrl(p.image)} target="_blank" rel="noreferrer">
                  {/* eslint-disable-next-line @next/next/no-img-element -- media served by Caddy */}
                  <img src={mediaUrl(p.image)} alt={p.legende || ev.titre} loading="lazy" className="aspect-[4/3] w-full object-cover" />
                </a>
                {p.legende && <figcaption className="text-sm text-muted-foreground">{p.legende}</figcaption>}
              </figure>
            ))}
          </div>
        </section>
      )}
    </article>
  );
}
