import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

// Workflow state as a catalogue stamp: the border style carries the state, colour only confirms it.
const styles: Record<string, string> = {
  BROUILLON: "border-dashed border-input text-muted-foreground",
  SOUMIS: "border-warning text-warning",
  VALIDE: "border-double border-[3px] border-success text-success",
  VERROUILLE: "border-foreground bg-foreground text-background",
  A_VERIFIER: "border-warning text-warning",
  ECHEC: "border-destructive text-destructive",
};

export function StatusBadge({ statut }: { statut?: string }) {
  if (!statut) return null;
  return (
    <span
      className={cn(
        "font-display inline-flex items-center border-2 px-1.5 py-px text-[0.6875rem] leading-4 font-medium tracking-[0.08em] uppercase",
        styles[statut] ?? "border-input text-muted-foreground",
      )}
    >
      {t.espace.statut[statut as keyof typeof t.espace.statut] ?? statut}
    </span>
  );
}
