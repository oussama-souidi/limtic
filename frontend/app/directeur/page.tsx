import type { Metadata } from "next";
import Link from "next/link";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { PublicationItem } from "@/components/site/publication-item";
import { api } from "@/lib/api/server";
import { initials, mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.public.director.title };

/** Director's text is entered by admins only; we still render it as plain paragraphs (no raw HTML). */
function paragraphs(html: string) {
  return html.replace(/<\/p>/g, "\n\n").replace(/<br\s*\/?>/g, "\n").replace(/<[^>]+>/g, "").split(/\n{2,}/).map((s) => s.trim()).filter(Boolean);
}

export default async function DirecteurPage() {
  const { data: d } = await api.GET("/api/directeur/");
  const r = t.public.director;
  if (!d) return <p className="py-16 text-center text-muted-foreground">{r.missing}</p>;
  const pubs = await api.GET("/api/publications/", { params: { query: { auteur: d.slug ?? "", page_size: 5 } } });
  return (
    <div className="grid gap-10 md:grid-cols-[16rem_1fr]">
      <aside className="flex flex-col gap-3">
        <Avatar className="size-40">
          {d.photo && <AvatarImage src={mediaUrl(d.photo)} alt={`${d.prenom} ${d.nom}`} />}
          <AvatarFallback className="font-display bg-wash text-4xl font-medium text-brand-ink">{initials(d.prenom, d.nom)}</AvatarFallback>
        </Avatar>
        <div>
          <p className="font-heading text-xl font-semibold">{d.prenom} {d.nom.toUpperCase()}</p>
          <p className="text-sm text-muted-foreground">{d.grade_label}</p>
          <p className="text-sm text-muted-foreground">{t.public.researchers.director}</p>
        </div>
        {d.email && <a href={`mailto:${d.email}`} className="text-sm text-brand-ink hover:underline">{d.email}</a>}
        <Link href={`/chercheurs/${d.slug}`} className="text-sm text-brand-ink hover:underline">{t.public.researchers.tabs.about}</Link>
      </aside>
      <div className="flex flex-col gap-8">
        <section>
          <h1 className="text-3xl font-semibold">{r.title}</h1>
          <div className="mt-4 flex max-w-prose flex-col gap-4 leading-relaxed">
            {paragraphs(d.mot_du_directeur || d.biographie || "").map((p, i) => <p key={i}>{p}</p>)}
          </div>
        </section>
        <section>
          <h2 className="text-xl font-semibold">{r.recent}</h2>
          <div className="divide-y">{pubs.data?.results.map((p) => <PublicationItem key={p.id} pub={p} />)}</div>
        </section>
      </div>
    </div>
  );
}
