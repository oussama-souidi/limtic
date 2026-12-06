import { cn } from "@/lib/utils";

// The 3×3 pixel mark of the LIMTIC logo; three squares are dimmed, as on the printed logo.
const DIM = new Set([1, 3, 8]);

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 33 33" aria-hidden="true" className={cn("size-8 shrink-0", className)}>
      {Array.from({ length: 9 }, (_, i) => (
        <rect
          key={i}
          x={(i % 3) * 12}
          y={Math.floor(i / 3) * 12}
          width="9"
          height="9"
          fill="var(--brand)"
          opacity={DIM.has(i) ? 0.35 : 1}
        />
      ))}
    </svg>
  );
}

export function Wordmark({ name, className }: { name: string; className?: string }) {
  return (
    <span className={cn("flex items-center gap-2.5", className)}>
      <LogoMark />
      <span className="font-display text-[2rem] leading-none font-medium tracking-[-0.02em] lowercase">
        {name}
      </span>
    </span>
  );
}
