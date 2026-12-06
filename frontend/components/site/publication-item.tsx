import Link from "next/link";
import type { Publication } from "@/lib/api/types";
import { t } from "@/messages/fr";
import { RankBadge } from "./rank-badge";

const TYPE_CODE: Record<string, string> = {
  JOURNAL: "REV",
  CONF_INT: "CI",
  CONF_NAT: "CN",
  CHAPITRE: "CH",
  OUVRAGE: "OUV",
  RAPPORT: "RT",
};

/** Call number shown in the record margin: lab · type · year · record id. */
export function cote(pub: Pick<Publication, "id" | "type" | "annee">) {
  return `LIM·${TYPE_CODE[pub.type] ?? "PUB"}·${pub.annee}·${String(pub.id).padStart(3, "0")}`;
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <span className="min-w-0">
      <span className="field-label mr-1.5 text-foreground">{label}</span>
      {children}
    </span>
  );
}

/** A publication as a catalogue record: call number, title, ruled fields, rank stamp. */
export function PublicationItem({ pub }: { pub: Publication }) {
  const venue = pub.venue?.acronyme || pub.venue?.nom;
  const f = t.public.publications.fields;
  return (
    <article className="grid gap-x-6 gap-y-2 border-b border-rule py-5 md:grid-cols-[9.5rem_1fr_auto]">
      <p className="cote">
        {cote(pub)}
        <span className="block font-sans text-xs font-normal text-muted-foreground">{pub.type_label}</span>
      </p>
      <div className="min-w-0">
        <h3 className="font-sans text-lg leading-snug font-bold tracking-normal">
          {pub.doi ? (
            <a href={`https://doi.org/${pub.doi}`} target="_blank" rel="noreferrer" className="hover:underline">
              {pub.titre}
            </a>
          ) : (
            pub.titre
          )}
        </h3>
        <p className="mt-2 flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted-foreground">
          <Field label={f.authors}>
            {pub.auteurs.map((a, i) => (
              <span key={a.ordre}>
                {i > 0 && ", "}
                {a.membre ? (
                  <Link href={`/chercheurs/${a.membre.slug}`} className="text-foreground underline decoration-rule hover:decoration-foreground">
                    {a.membre.prenom} {a.membre.nom}
                  </Link>
                ) : (
                  a.nom_externe
                )}
              </span>
            ))}
          </Field>
          {venue && (
            <Field label={f.venue}>
              <span className="italic">{venue}</span>
            </Field>
          )}
          <Field label={f.year}>{pub.annee}</Field>
          {pub.citations != null && <Field label={f.citations}>{pub.citations}</Field>}
        </p>
      </div>
      <div className="md:justify-self-end">
        <RankBadge rank={pub.classement} source={pub.source_classement} size="lg" />
      </div>
    </article>
  );
}
