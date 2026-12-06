import type { Metadata } from "next";
import Link from "next/link";
import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CiteButtons, DownloadButton } from "@/components/documents/doc-actions";
import { sessionHeaders } from "@/components/documents/session";
import type { DocumentDetail } from "@/components/documents/types";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

async function getDocument(id: number) {
  if (!Number.isInteger(id)) return undefined;
  const { data } = await api.GET("/api/documents/{id}/", {
    params: { path: { id } },
    headers: await sessionHeaders(),
  });
  return data;
}

export async function generateMetadata({ params }: PageProps<"/documents/[id]">): Promise<Metadata> {
  const doc = await getDocument(Number((await params).id));
  return { title: doc?.titre || t.documents.search.title };
}

function bibtex(doc: DocumentDetail) {
  const first = doc.auteurs[0]?.nom_affiche.split(" ").pop() ?? "doc";
  const kind = doc.type === "THESE" ? "phdthesis" : doc.type === "MASTERE" ? "mastersthesis" : doc.type === "RAPPORT" ? "techreport" : "article";
  const fields = [
    ["title", doc.titre],
    ["author", doc.auteurs.map((a) => a.nom_affiche).join(" and ")],
    ["year", doc.annee ? String(doc.annee) : ""],
    ["doi", doc.doi],
    ["journal", doc.publication?.venue ?? ""],
  ].filter(([, v]) => v);
  return `@${kind}{${first}${doc.annee ?? ""},\n${fields.map(([k, v]) => `  ${k} = {${v}}`).join(",\n")}\n}`;
}

function citation(doc: DocumentDetail) {
  const authors = doc.auteurs.map((a) => a.nom_affiche).join(", ");
  return [authors, doc.annee && `(${doc.annee})`, doc.titre, doc.publication?.venue, doc.doi && `https://doi.org/${doc.doi}`]
    .filter(Boolean)
    .join(". ");
}

export default async function DocumentPage({ params }: PageProps<"/documents/[id]">) {
  const id = Number((await params).id);
  const doc = await getDocument(id);
  if (!doc) notFound();
  const { data: similar } = await api.GET("/api/documents/{id}/similar/", {
    params: { path: { id } },
    headers: await sessionHeaders(),
  });
  const d = t.documents.detail;
  // Coming from a result list: offer the way back to it, query and filters included.
  const referer = (await headers()).get("referer") ?? "";
  const back = (() => {
    try {
      const u = new URL(referer);
      return u.pathname === "/recherche" ? `${u.pathname}${u.search}` : null;
    } catch { return null; }
  })();
  const abstracts = [
    ["fr", t.documents.languages.fr, doc.resume_auteur_fr],
    ["en", t.documents.languages.en, doc.resume_auteur_en],
  ].filter(([, , text]) => text) as [string, string, string][];

  return (
    <div className="grid gap-10 lg:grid-cols-[1fr_18rem]">
      <article className="flex min-w-0 flex-col gap-6">
        {back && (
          <Link href={back} className="inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
            <ArrowLeft className="size-4" /> {d.backToResults}
          </Link>
        )}
        <header className="flex flex-col gap-3 border-b pb-6">
          <div className="flex flex-wrap gap-2">
            <Badge variant="secondary">{doc.type_label}</Badge>
            {doc.annee && <Badge variant="outline">{doc.annee}</Badge>}
            {doc.langue && <Badge variant="outline">{t.documents.languages[doc.langue] ?? doc.langue}</Badge>}
            {doc.nb_pages && <Badge variant="outline">{d.pages(doc.nb_pages)}</Badge>}
            {doc.visibilite && doc.visibilite !== "PUBLIC" && (
              <span title={doc.visibilite === "PUBLIC_RESUME" ? undefined : d.restricted}
                className="font-display border-2 border-warning px-1.5 py-px text-[0.6875rem] leading-4 font-medium tracking-[0.08em] text-warning uppercase">
                {t.documents.visibility[doc.visibilite]}
              </span>
            )}
          </div>
          <h1 className="text-3xl font-semibold leading-tight">{doc.titre}</h1>
          <p className="text-muted-foreground">
            {doc.auteurs.map((a, i) => (
              <span key={i}>
                {i > 0 && ", "}
                {a.membre ? (
                  <Link href={`/chercheurs/${a.membre.slug}`} className="text-foreground hover:underline">
                    {a.nom_affiche}
                  </Link>
                ) : (
                  a.nom_affiche
                )}
              </span>
            ))}
          </p>
          <div className="flex flex-wrap gap-2">
            {doc.telechargeable ? (
              <DownloadButton id={doc.id} />
            ) : (
              <p className="text-sm text-muted-foreground">{d.downloadUnavailable}</p>
            )}
            <CiteButtons bibtex={bibtex(doc)} citation={citation(doc)} />
          </div>
        </header>

        <section className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold">{d.abstract}</h2>
          {abstracts.length === 1 ? (
            <p lang={abstracts[0][0]} className="max-w-measure leading-relaxed">{abstracts[0][2]}</p>
          ) : abstracts.length > 1 ? (
            <Tabs defaultValue={abstracts[0][0]}>
              <TabsList>
                {abstracts.map(([lang, label]) => (
                  <TabsTrigger key={lang} value={lang}>
                    {label}
                  </TabsTrigger>
                ))}
              </TabsList>
              {abstracts.map(([lang, , text]) => (
                <TabsContent key={lang} value={lang} lang={lang} className="pt-3 leading-relaxed">
                  {text}
                </TabsContent>
              ))}
            </Tabs>
          ) : doc.resume_auto ? (
            <p className="leading-relaxed">{doc.resume_auto}</p>
          ) : (
            <p className="text-muted-foreground">{d.noAbstract}</p>
          )}
          {(abstracts.length > 0 || doc.resume_auto) && (
            <p className="text-xs text-muted-foreground">
              {d.abstractOrigin} : {doc.origine_resume_label}
            </p>
          )}
        </section>

        <section id="similaires" className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold">{d.similar}</h2>
          {similar?.length ? (
            <ul className="flex flex-col gap-2">
              {similar.map((s) => (
                <li key={s.id}>
                  <Link href={`/documents/${s.id}`} className="text-brand-ink hover:underline">
                    {s.titre}
                  </Link>{" "}
                  <span className="text-sm text-muted-foreground">{s.annee}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-muted-foreground">{d.noSimilar}</p>
          )}
        </section>
      </article>

      <aside className="flex flex-col gap-6 text-sm">
        {doc.mots_cles.length > 0 && (
          <div>
            <h2 className="mb-2 font-medium">{d.keywords}</h2>
            <div className="flex flex-wrap gap-1.5">
              {doc.mots_cles.map((m) => (
                <Badge key={m.libelle} variant="secondary" render={<Link href={`/recherche?q=${encodeURIComponent(`"${m.libelle}"`)}`} />}>
                  {m.libelle}
                </Badge>
              ))}
            </div>
          </div>
        )}
        {doc.axes.length > 0 && (
          <div>
            <h2 className="mb-2 font-medium">{d.axes}</h2>
            <ul className="flex flex-col gap-1">
              {doc.axes.map((a) => (
                <li key={a.id}>
                  <Link href={`/recherche?axe=${a.slug}`} className="text-brand-ink hover:underline">
                    {a.intitule}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        )}
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-2">
          {doc.doi && (
            <>
              <dt className="text-muted-foreground">{d.doi}</dt>
              <dd>
                <a href={`https://doi.org/${doc.doi}`} target="_blank" rel="noreferrer" className="break-all text-brand-ink hover:underline">
                  {doc.doi}
                </a>
              </dd>
            </>
          )}
          {doc.publication?.venue && (
            <>
              <dt className="text-muted-foreground">{d.venue}</dt>
              <dd>
                {doc.publication.venue} {doc.publication.classement && <Badge variant="outline">{doc.publication.classement}</Badge>}
              </dd>
            </>
          )}
        </dl>
        {doc.publication && (
          <Link href={`/publications?q=${encodeURIComponent(doc.publication.titre)}`} className="text-brand-ink hover:underline">
            {d.publication}
          </Link>
        )}
      </aside>
    </div>
  );
}
