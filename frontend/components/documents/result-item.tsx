import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { t } from "@/messages/fr";
import type { SearchHit } from "./types";

/** One search hit. `titre_html` and `extrait.texte` are HTML-escaped by Django, with <mark>. */
export function ResultItem({ hit }: { hit: SearchHit }) {
  const d = hit.document;
  const s = t.documents.search;
  return (
    <article className="py-4">
      <h3 className="font-sans text-base font-medium leading-snug">
        <Link
          href={`/documents/${d.id}`}
          className="text-primary hover:underline [&_mark]:bg-accent [&_mark]:text-accent-foreground"
          dangerouslySetInnerHTML={{ __html: hit.titre_html }}
        />
      </h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {d.auteurs.map((a, i) => (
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
        <p className="mt-2 text-sm leading-relaxed [&_mark]:rounded-sm [&_mark]:bg-accent [&_mark]:px-0.5 [&_mark]:text-accent-foreground">
          {hit.extrait.page != null ? (
            <span className="mr-2 text-xs font-medium text-muted-foreground">{s.page(hit.extrait.page)}</span>
          ) : (
            <span className="mr-2 text-xs font-medium text-muted-foreground">{s.fromAbstract}</span>
          )}
          <span dangerouslySetInnerHTML={{ __html: `… ${hit.extrait.texte} …` }} />
        </p>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
        {d.annee && <span>{d.annee}</span>}
        <Badge variant="secondary">{d.type_label}</Badge>
        {d.langue && <Badge variant="outline">{t.documents.languages[d.langue] ?? d.langue}</Badge>}
        {d.axes.map((a) => (
          <Badge key={a.id} variant="outline" render={<Link href={`/recherche?axe=${a.slug}`} />}>
            {a.intitule}
          </Badge>
        ))}
        <Link href={`/documents/${d.id}`} className="ml-auto text-primary hover:underline">
          {s.open}
        </Link>
        <Link href={`/documents/${d.id}#similaires`} className="text-primary hover:underline">
          {s.similar}
        </Link>
      </div>
    </article>
  );
}
