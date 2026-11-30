"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LogOut } from "lucide-react";
import { logout, useMe } from "@/lib/auth";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";
import { navA } from "./nav-a";
import { navB } from "./nav-b";

export function EspaceSidebar() {
  const me = useMe();
  const pathname = usePathname();
  const items = [...navA, ...navB].filter((i) => me.role && i.roles.includes(me.role));
  return (
    <nav aria-label={t.espace.title} className="flex flex-col gap-1 md:sticky md:top-24">
      <p className="px-3 pb-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
        {t.espace.role[me.role ?? "MEMBRE"]}
      </p>
      {items.map(({ href, label, icon: Icon }) => {
        const active = href === "/espace" ? pathname === href : pathname.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex items-center gap-2 rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground",
              active && "bg-muted font-medium text-foreground",
            )}
          >
            <Icon className="size-4" /> {label}
          </Link>
        );
      })}
      <button
        onClick={logout}
        className="mt-4 flex items-center gap-2 rounded-md px-3 py-2 text-left text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
      >
        <LogOut className="size-4" /> {t.common.nav.logout}
      </button>
    </nav>
  );
}
