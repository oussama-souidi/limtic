import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

// Venue ranking stamp (§3.7.3): Scimago Q1–Q4 or CORE A*, A, B, C.
// Top ranks are the inverted stamp (green on black); the rest step down in ink.
const TOP = new Set(["Q1", "A*"]);
const STRONG = new Set(["Q2", "A"]);

export function RankBadge({
  rank,
  source,
  size = "sm",
}: {
  rank?: string;
  source?: string;
  size?: "sm" | "lg";
}) {
  if (!rank) return null;
  const quartile = /^Q\d$/.test(rank);
  const label = quartile ? rank : `CORE ${rank}`;
  return (
    <span
      title={t.public.publications.rankTitle(label, source)}
      className={cn(
        "font-display inline-grid shrink-0 place-items-center border-2 font-semibold leading-none",
        size === "lg"
          ? quartile
            ? "size-14 text-xl"
            : "h-14 min-w-14 px-2 text-sm"
          : "h-6 min-w-8 px-1.5 text-xs",
        TOP.has(rank)
          ? "border-foreground bg-foreground text-brand dark:border-brand dark:bg-brand dark:text-on-brand"
          : STRONG.has(rank)
            ? "border-foreground text-foreground"
            : "border-rule text-muted-foreground",
      )}
    >
      {label}
    </span>
  );
}
