import { cn } from "@/lib/utils";

const styles: Record<string, string> = {
  Q1: "bg-rank-q1/15 text-rank-q1 border-rank-q1/30",
  Q2: "bg-rank-q2/15 text-rank-q2 border-rank-q2/30",
  Q3: "bg-rank-q3/15 text-rank-q3 border-rank-q3/30",
  Q4: "bg-rank-q4/15 text-rank-q4 border-rank-q4/30",
  "A*": "bg-rank-gold/20 text-rank-gold border-rank-gold/40",
  A: "bg-rank-q1/15 text-rank-q1 border-rank-q1/30",
  B: "bg-rank-q2/15 text-rank-q2 border-rank-q2/30",
  C: "bg-rank-q4/15 text-rank-q4 border-rank-q4/30",
};

// Venue ranking badge (§3.7.3): Scimago Q1–Q4 or CORE A-star, A, B, C.
export function RankBadge({ rank, source }: { rank?: string; source?: string }) {
  if (!rank) return null;
  const label = /^Q\d$/.test(rank) ? rank : `CORE ${rank}`;
  return (
    <span
      title={source ? `Source : ${source}` : undefined}
      className={cn(
        "inline-flex items-center rounded border px-1.5 py-0.5 text-xs font-semibold",
        styles[rank] ?? styles.Q4,
      )}
    >
      {label}
    </span>
  );
}
