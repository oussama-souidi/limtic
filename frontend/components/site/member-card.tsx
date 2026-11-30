import Link from "next/link";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import type { Membre } from "@/lib/api/types";
import { initials, mediaUrl } from "@/lib/media";

export function MemberCard({ m }: { m: Membre }) {
  return (
    <Link
      href={`/chercheurs/${m.slug}`}
      className="flex items-start gap-4 rounded-lg border bg-card p-4 transition-colors hover:border-primary/50 focus-visible:ring-3 focus-visible:ring-ring/50 outline-none"
    >
      <Avatar className="size-14">
        {m.photo && <AvatarImage src={mediaUrl(m.photo)} alt="" />}
        <AvatarFallback className="bg-accent text-accent-foreground">
          {initials(m.prenom, m.nom)}
        </AvatarFallback>
      </Avatar>
      <div className="min-w-0">
        <p className="font-medium">
          {m.prenom} {m.nom.toUpperCase()}
        </p>
        <p className="text-sm text-muted-foreground">{m.grade_label || m.categorie_label}</p>
        {m.specialite && <p className="mt-1 truncate text-sm">{m.specialite}</p>}
      </div>
    </Link>
  );
}
