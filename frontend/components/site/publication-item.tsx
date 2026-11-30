import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import type { Publication } from "@/lib/api/types";
import { t } from "@/messages/fr";
import { RankBadge } from "./rank-badge";

/** Scholar-style publication row. */
export function PublicationItem({ pub }: { pub: Publication }) {
  const venue = pub.venue?.acronyme || pub.venue?.nom;
  return (
    <article className="py-4">
      <h3 className="font-sans text-base font-medium leading-snug">
        {pub.doi ? (
          <a
            href={`https://doi.org/${pub.doi}`}
            target="_blank"
            rel="noreferrer"
            className="text-primary hover:underline"
          >
            {pub.titre}
          </a>
        ) : (
          pub.titre
        )}
      </h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {pub.auteurs.map((a, i) => (
          <span key={a.ordre}>
            {i > 0 && ", "}
            {a.membre ? (
              <Link href={`/chercheurs/${a.membre.slug}`} className="text-foreground hover:underline">
                {a.membre.prenom} {a.membre.nom}
              </Link>
            ) : (
              a.nom_externe
            )}
          </span>
        ))}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
        {venue && <span className="italic">{venue}</span>}
        <span>· {pub.annee}</span>
        <Badge variant="secondary">{pub.type_label}</Badge>
        <RankBadge rank={pub.classement} source={pub.source_classement} />
        {pub.citations != null && <span>{t.public.publications.citations(pub.citations)}</span>}
      </div>
    </article>
  );
}
