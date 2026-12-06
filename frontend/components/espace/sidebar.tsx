"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { LogOut } from "lucide-react";
import { logout, useMe } from "@/lib/auth";
import { get, type Page } from "@/lib/api/send";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";
import { nav as entries } from "./nav";
import type { NavGroup } from "./nav-types";

export function EspaceSidebar() {
  const me = useMe();
  const pathname = usePathname();
  const nav = useRef<HTMLElement>(null);
  useEffect(() => {
    nav.current?.querySelector("[aria-current=page]")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [pathname]);
  const items = entries.filter((i) => me.role && i.roles.includes(me.role));
  const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  // Pending work per entry, so an admin sees where to go without opening each page.
  const [counts, setCounts] = useState<Record<string, number>>({});
  useEffect(() => {
    if (!admin) return;
    const count = (url: string) => get<Page<unknown>>(url).then((r) => r?.count ?? 0, () => 0);
    Promise.all([
      count("/api/gestion/publications/?statut=SOUMIS&page_size=1"),
      count("/api/documents/?statut=A_VERIFIER&page_size=1"),
      count("/api/contact/?lu=false&page_size=1"),
    ]).then(([pubs, docs, msgs]) => setCounts({
      "/espace/publications": pubs, "/espace/documents": docs, "/espace/messages": msgs,
    }));
  }, [admin, pathname]);
  const groups = [...new Set(items.map((i) => i.group))] as NavGroup[];
  return (
    <nav ref={nav} aria-label={t.espace.title} className="-mx-6 flex gap-1 overflow-x-auto border-b-[3px] border-brand px-6 md:mx-0 md:flex-col md:gap-0 md:overflow-visible md:border-b-0 md:px-0 md:sticky md:top-6">
      <p className="field-label hidden border-b border-foreground px-3 pb-2 text-muted-foreground md:block">
        {t.espace.role[me.role ?? "MEMBRE"]}
      </p>
      {groups.map((g) => (
        <div key={g} role="group" aria-labelledby={groups.length > 1 ? `nav-${g}` : undefined} className="contents md:mt-4 md:block md:first-of-type:mt-0">
          {groups.length > 1 && (
            <p id={`nav-${g}`} className="field-label hidden px-3 pt-2 pb-1 text-muted-foreground md:block">
              {t.espace.navGroups[g]}
            </p>
          )}
          {items.filter((i) => i.group === g).map(({ href, label, icon: Icon }) => {
            const active = href === "/espace" ? pathname === href : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "font-display flex shrink-0 items-center gap-2.5 whitespace-nowrap rounded-t-[3px] border border-b-0 border-rule bg-wash px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-foreground md:rounded-none md:border-x-0 md:border-t-0 md:border-b md:bg-transparent md:hover:bg-wash",
                  active && "border-brand bg-brand font-medium text-on-brand hover:bg-brand hover:text-on-brand md:bg-brand md:hover:bg-brand",
                )}
              >
                <Icon className="size-4" /> {label}
                {counts[href] ? (
                  <span className="ml-auto font-mono text-xs tabular-nums" aria-label={t.espace.pending(counts[href])}>{counts[href]}</span>
                ) : null}
              </Link>
            );
          })}
        </div>
      ))}
      <button
        onClick={logout}
        className="font-display flex shrink-0 items-center gap-2.5 whitespace-nowrap px-3 md:mt-4 py-2 text-left text-sm text-muted-foreground hover:bg-wash hover:text-foreground"
      >
        <LogOut className="size-4" /> {t.common.nav.logout}
      </button>
    </nav>
  );
}
