import Link from "next/link";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import type { Membre } from "@/lib/api/types";
import { initials, mediaUrl } from "@/lib/media";

// Students are shown by their programme, which reads the same for everyone.
const programme: Record<string, string> = { DOCTORANT: "Doctorat", MASTERIEN: "Mastère de recherche" };

/** A member as an authority record: square portrait, name, grade in small caps, speciality. */
export function MemberCard({ m }: { m: Membre }) {
  return (
    <Link
      href={`/chercheurs/${m.slug}`}
      className="group flex items-start gap-4 border-t border-foreground py-4 focus-visible:bg-wash"
    >
      <Avatar className="size-16 rounded-none after:rounded-none">
        {m.photo && <AvatarImage src={mediaUrl(m.photo)} alt="" className="rounded-none grayscale group-hover:grayscale-0" />}
        <AvatarFallback className="font-display rounded-none bg-wash text-lg font-medium text-brand-ink">
          {initials(m.prenom, m.nom)}
        </AvatarFallback>
      </Avatar>
      <div className="min-w-0">
        <p className="font-bold group-hover:underline">
          {m.prenom} {m.nom.toUpperCase()}
        </p>
        <p className="field-label mt-1 text-brand-ink">{m.grade_label || programme[m.categorie] || m.categorie_label}</p>
        {m.specialite && <p className="mt-1 line-clamp-2 text-sm text-muted-foreground">{m.specialite}</p>}
        <p className="cote mt-1">LIM·{m.categorie.slice(0, 2)}·{String(m.id).padStart(3, "0")}</p>
      </div>
    </Link>
  );
}
