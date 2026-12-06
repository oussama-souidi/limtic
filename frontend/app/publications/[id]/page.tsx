import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, Download, ExternalLink, FileText } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { cote } from "@/components/site/publication-item";
import { RankBadge } from "@/components/site/rank-badge";
import { SectionHead } from "@/components/site/section-head";
import { api } from "@/lib/api/server";
import { indexations } from "@/lib/labels";
import { t } from "@/messages/fr";

async function getPublication(id: number) {
  if (!Number.isInteger(id)) return undefined;
  const { data } = await api.GET("/api/publications/{id}/", { params: { path: { id } } });
  return data;
}

export async function generateMetadata({ params }: PageProps<"/publications/[id]">): Promise<Metadata> {
  const pub = await getPublication(Number((await params).id));
  return { title: pub?.titre ?? t.public.publications.title };
}

/** A publication's own catalogue record: the page evaluators land on from the feed and lists. */
export default async function PublicationPage({ params }: PageProps<"/publications/[id]">) {
  const pub = await getPublication(Number((await params).id));
  if (!pub) notFound();
  const p = t.public.publications;
  const d = p.detail;
  const venue = pub.venue?.nom;
  const where = [
    venue,
    pub.volume && d.volume(pub.volume),
    pub.numero && d.numero(pub.numero),
    pub.pages && d.pages(pub.pages),
    pub.lieu,
    pub.editeur,
  ].filter(Boolean).join(", ");

  return (
    <div className="grid gap-10 lg:grid-cols-[1fr_18rem]">
      <article className="flex min-w-0 flex-col gap-6">
        <Link href="/publications" className="inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
          <ArrowLeft className="size-4" /> {d.back}
        </Link>
        <header className="flex flex-col gap-3 border-b border-foreground pb-6">
          <p className="cote">{cote(pub)} · {pub.type_label}</p>
          <h1 className="font-display text-3xl leading-tight font-medium md:text-4xl">{pub.titre}</h1>
          <p className="text-muted-foreground">
            {pub.auteurs.map((a, i) => (
              <span key={a.ordre}>
                {i > 0 && ", "}
                {a.membre ? (
                  <Link href={`/chercheurs/${a.membre.slug}`} className="text-foreground underline decoration-rule hover:decoration-foreground">
                    {a.membre.prenom} {a.membre.nom}
                  </Link>
                ) : a.nom_externe}
              </span>
            ))}
          </p>
          {where && <p className="text-sm"><span className="italic">{where}</span> · {pub.annee}</p>}
          <div className="flex flex-wrap gap-2 pt-2">
            {pub.document && (
              <Link href={`/documents/${pub.document}`} className={buttonVariants()}>
                <FileText /> {d.fullText}
              </Link>
            )}
            {pub.doi && (
              <a href={`https://doi.org/${pub.doi}`} target="_blank" rel="noreferrer" className={buttonVariants({ variant: "outline" })}>
                <ExternalLink /> {d.publisher}
              </a>
            )}
            <a href={`/api/publications/export/bibtex/?id=${pub.id}`} className={buttonVariants({ variant: "outline" })}>
              <Download /> {d.bibtex}
            </a>
          </div>
        </header>
        <section aria-labelledby="abstract-title">
          <SectionHead id="abstract-title" title={d.abstract} />
          <p className="max-w-measure pt-3 leading-relaxed">{pub.resume || <span className="text-muted-foreground">{d.noAbstract}</span>}</p>
        </section>
      </article>
      <aside className="flex flex-col gap-6 text-sm">
        {pub.classement && (
          <div>
            <h2 className="field-label text-muted-foreground">{d.rank}</h2>
            <div className="mt-2"><RankBadge rank={pub.classement} source={pub.source_classement} size="lg" /></div>
          </div>
        )}
        {pub.indexation && (
          <div>
            <h2 className="field-label text-muted-foreground">{d.indexation}</h2>
            <p className="mt-1">{Object.fromEntries(indexations)[pub.indexation] ?? pub.indexation}</p>
          </div>
        )}
        {pub.citations != null && (
          <div>
            <h2 className="field-label text-muted-foreground">{p.fields.citations}</h2>
            <p className="font-display mt-1 text-2xl tabular-nums">{pub.citations}</p>
          </div>
        )}
        {pub.doi && (
          <div>
            <h2 className="field-label text-muted-foreground">{d.doi}</h2>
            <p className="mt-1 break-all font-mono text-xs">{pub.doi}</p>
          </div>
        )}
        {pub.axes.length > 0 && (
          <div>
            <h2 className="field-label text-muted-foreground">{d.axes}</h2>
            <ul className="mt-1 flex flex-col gap-1">
              {pub.axes.map((a) => <li key={a.slug}><Link href={`/axes/${a.slug}`} className="text-brand-ink hover:underline">{a.intitule}</Link></li>)}
            </ul>
          </div>
        )}
        {pub.mots_cles.length > 0 && (
          <div>
            <h2 className="field-label text-muted-foreground">{d.keywords}</h2>
            <p className="mt-1">{pub.mots_cles.join(" · ")}</p>
          </div>
        )}
      </aside>
    </div>
  );
}
