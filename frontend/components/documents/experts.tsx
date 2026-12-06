import Link from "next/link";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import type { components } from "@/lib/api/schema";
import { initials, mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

type Expert = components["schemas"]["Expert"];

/** Members whose documents are closest to the query (expert finder), above the results. */
export function Experts({ experts }: { experts: Expert[] }) {
  const s = t.documents.search;
  return (
    <section aria-labelledby="experts-title" className="mt-4 bg-wash p-4">
      <h2 id="experts-title" className="field-label text-muted-foreground">{s.experts}</h2>
      <p className="mt-1 text-xs text-muted-foreground">{s.expertsHelp}</p>
      <ul className="mt-3 grid gap-3 sm:grid-cols-2">
        {experts.map(({ membre: m, nb_documents, documents }) => (
          <li key={m.id} className="flex min-w-0 items-start gap-3">
            <Avatar className="size-10">
              {m.photo && <AvatarImage src={mediaUrl(m.photo)} alt="" />}
              <AvatarFallback className="bg-background text-sm text-brand-ink">{initials(m.prenom, m.nom)}</AvatarFallback>
            </Avatar>
            <span className="min-w-0">
              <Link href={`/chercheurs/${m.slug}`} className="block text-sm font-bold hover:underline">
                {m.prenom} {m.nom.toUpperCase()}
              </Link>
              <span className="block text-xs text-muted-foreground">
                {[m.grade_label, s.expertDocs(nb_documents)].filter(Boolean).join(" · ")}
              </span>
              <Link href={`/documents/${documents[0].id}`} className="mt-0.5 line-clamp-1 text-xs text-brand-ink hover:underline">
                {documents[0].titre}
              </Link>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
