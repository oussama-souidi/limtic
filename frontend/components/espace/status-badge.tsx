import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

const styles: Record<string, string> = {
  BROUILLON: "bg-muted text-muted-foreground",
  SOUMIS: "bg-warning/15 text-warning",
  VALIDE: "bg-success/15 text-success",
  VERROUILLE: "bg-accent text-accent-foreground",
};

export function StatusBadge({ statut }: { statut?: string }) {
  if (!statut) return null;
  return (
    <span className={cn("inline-flex rounded px-1.5 py-0.5 text-xs font-medium", styles[statut])}>
      {t.espace.statut[statut as keyof typeof t.espace.statut] ?? statut}
    </span>
  );
}
