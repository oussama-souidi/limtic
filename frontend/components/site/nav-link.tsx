"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

function useActive(href: string, also: readonly string[] = []) {
  const pathname = usePathname();
  if (href === "/") return pathname === "/";
  return [href, ...also].some((h) => pathname.startsWith(h));
}

/** Drawer guide tab: the catalogue's index into each section. */
export function NavTab({ href, also, children }: { href: string; also?: readonly string[]; children: React.ReactNode }) {
  const active = useActive(href, also);
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "font-display -mb-px rounded-t-[3px] border border-b-0 px-4 pt-2.5 pb-2 text-sm font-medium transition-colors",
        active
          ? "border-brand bg-brand text-on-brand"
          : "border-rule bg-wash text-foreground hover:bg-accent",
      )}
    >
      {children}
    </Link>
  );
}

/** Plain index entry, for the mobile menu. */
export function NavLink({ href, also, children }: { href: string; also?: readonly string[]; children: React.ReactNode }) {
  const active = useActive(href, also);
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "font-display flex items-center gap-3 border-b border-rule py-3 text-base font-medium",
        active ? "text-foreground" : "text-muted-foreground hover:text-foreground",
      )}
    >
      <span aria-hidden className={cn("size-2.5", active ? "bg-brand" : "bg-rule")} />
      {children}
    </Link>
  );
}
