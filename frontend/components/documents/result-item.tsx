import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { t } from "@/messages/fr";
import type { SearchHit } from "./types";

/** One search hit. `titre_html` and `extrait.texte` are HTML-escaped by Django, with <mark>. */
export function ResultItem({ hit }: { hit: SearchHit }) {
  const d = hit.document;
  const s = t.documents.search;
  return (
    <article className="grid gap-x-6 gap-y-1 border-b border-rule py-5 md:grid-cols-[7.5rem_1fr]">
      <p className="cote">
        DOC·{d.annee ?? "—"}·{String(d.id).padStart(3, "0")}
        <span className="block font-sans text-xs font-normal text-muted-foreground">{d.type_label}</span>
        {d.visibilite && d.visibilite !== "PUBLIC" && d.visibilite !== "PUBLIC_RESUME" && (
          <span className="font-display mt-1 inline-block border-2 border-warning px-1 text-[0.625rem] leading-4 tracking-[0.08em] text-warning uppercase">
            {t.documents.visibility[d.visibilite]}
          </span>
        )}
      </p>
      <div className="min-w-0">
      <h3 className="font-sans text-lg leading-snug font-bold tracking-normal">
        <Link
          href={`/documents/${d.id}`}
          className="hover:underline [&_mark]:bg-brand [&_mark]:text-on-brand"
          dangerouslySetInnerHTML={{ __html: hit.titre_html }}
        />
      </h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {d.auteurs.filter((a) => a.nom_affiche).map((a, i) => (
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
      {hit.extrait && (
        <p className="mt-2 max-w-[32rem] text-sm leading-relaxed [&_mark]:bg-accent [&_mark]:px-0.5 [&_mark]:text-accent-foreground">
          {hit.extrait.page != null ? (
            <span className="mr-2 text-xs font-medium text-muted-foreground">{s.page(hit.extrait.page)}</span>
          ) : (
            <span className="mr-2 text-xs font-medium text-muted-foreground">{s.fromAbstract}</span>
          )}
          {hit.extrait.source === "passage" && (
            <span className="mr-2 text-xs font-medium text-muted-foreground">{s.fromPassage}</span>
          )}
          <span dangerouslySetInnerHTML={{ __html: `… ${hit.extrait.texte} …` }} />
        </p>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
        {d.langue && <Badge variant="outline">{t.documents.languages[d.langue] ?? d.langue}</Badge>}
        {d.axes.map((a) => (
          <Badge key={a.id} variant="outline" render={<Link href={`/recherche?axe=${a.slug}`} />}>
            {a.intitule}
          </Badge>
        ))}
        <Link href={`/documents/${d.id}`} className="ml-auto text-brand-ink hover:underline">
          {s.open}
        </Link>
        <Link href={`/documents/${d.id}#similaires`} className="text-brand-ink hover:underline">
          {s.similar}
        </Link>
      </div>
      <details className="mt-2 text-xs text-muted-foreground">
        <summary className="cursor-pointer text-brand-ink hover:underline">{s.why.title}</summary>
        <ul className="mt-1 flex flex-col gap-0.5 pl-4">
          <li>
            {hit.pourquoi.termes.length > 0
              ? `${s.why.terms} : ${hit.pourquoi.termes.join(", ")}`
              : s.why.noTerms}
          </li>
          {hit.pourquoi.rang_lexical != null && <li>{s.why.lexicalRank(hit.pourquoi.rang_lexical)}</li>}
          {hit.pourquoi.rang_semantique != null && hit.pourquoi.similarite != null && (
            <li>{s.why.semanticRank(hit.pourquoi.rang_semantique, hit.pourquoi.similarite)}</li>
          )}
          <li>{s.why.shares(hit.pourquoi.part_lexicale, hit.pourquoi.part_semantique)}</li>
        </ul>
      </details>
      </div>
    </article>
  );
}
