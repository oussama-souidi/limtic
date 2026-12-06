"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu as MenuPrimitive } from "@base-ui/react/menu";
import {
  BookOpen, ChevronDown, ClipboardList, ExternalLink, FileChartColumn, Files, LayoutDashboard, LogOut,
  MessageSquareText, Plus, Search, UserCircle, UserCog, Users,
} from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { browserApi } from "@/lib/api/browser";
import { logout } from "@/lib/auth";
import { get, type Page } from "@/lib/api/send";
import type { Me, Schemas } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

type Item = { href: string; label: string; icon: React.ComponentType<{ className?: string }>; count?: number };
const a = t.common.nav.account;
const itemClass =
  "group/dropdown-menu-item flex cursor-default items-center gap-2 rounded-none px-2 py-1.5 text-sm outline-hidden select-none focus:bg-accent data-highlighted:bg-accent [&_svg]:size-4 [&_svg]:shrink-0 [&_svg]:text-muted-foreground";

/** The shortcuts each role needs most; the full list stays in the /espace sidebar. */
function shortcuts(me: Me, counts: Record<string, number>): Item[] {
  const role = me.role ?? "MEMBRE";
  if (role === "MEMBRE") {
    return [
      { href: "/espace", label: a.dashboard, icon: LayoutDashboard },
      { href: "/recherche", label: a.searchDocs, icon: Search },
      { href: "/questions", label: a.ask, icon: MessageSquareText },
    ];
  }
  if (role === "CHERCHEUR") {
    return [
      { href: "/espace", label: `${a.dashboard} · ${a.todo}`, icon: LayoutDashboard, count: counts.todo },
      { href: "/espace/publications/nouveau", label: a.newPublication, icon: Plus },
      { href: "/espace/publications", label: a.myPublications, icon: BookOpen },
      { href: "/espace/documents", label: a.upload, icon: Files },
      { href: "/espace/mes-fiches", label: a.myRecords, icon: ClipboardList },
    ];
  }
  return [
    { href: "/espace", label: `${a.dashboard} · ${a.queue}`, icon: LayoutDashboard, count: counts.queue },
    { href: "/espace/publications", label: a.toValidate, icon: BookOpen, count: counts.pubs },
    { href: "/espace/documents", label: a.documents, icon: Files, count: counts.docs },
    { href: "/espace/membres", label: a.members, icon: Users },
    { href: "/espace/rapports", label: a.report, icon: FileChartColumn },
    { href: "/espace/comptes", label: a.accounts, icon: UserCog },
  ];
}

function Row({ item }: { item: Item }) {
  const Icon = item.icon;
  return (
    <MenuPrimitive.LinkItem render={<Link href={item.href} />} className={itemClass}>
      <Icon />
      <span className="flex-1">{item.label}</span>
      {item.count ? <span className="font-mono text-xs tabular-nums text-brand-ink">{item.count}</span> : null}
    </MenuPrimitive.LinkItem>
  );
}

/**
 * "Mon espace" in the header. Signed in: a short menu of the actions this role uses most, with
 * waiting counts, then profile and logout. Anonymous: a plain link (to the login page).
 */
export function AccountMenu() {
  const pathname = usePathname();
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  const [counts, setCounts] = useState<Record<string, number>>({});

  useEffect(() => {
    // Re-checked on navigation: the header stays mounted across login and logout.
    browserApi.GET("/api/auth/me/").then(({ data }) => setMe(data ?? null), () => setMe(null));
  }, [pathname]);

  async function loadCounts(open: boolean) {
    if (!open || !me) return;
    const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
    const d = await get<Schemas["Dashboard"]>("/api/gestion/tableau-de-bord/").catch(() => null);
    const next: Record<string, number> = {};
    if (d) {
      next.todo = d.mes_elements.length;
      next.queue = d.a_valider.length;
      next.pubs = d.a_valider.filter((x) => x.type === "publication").length;
    }
    if (admin) {
      const docs = await get<Page<unknown>>("/api/documents/?statut=A_VERIFIER&page_size=1").catch(() => null);
      next.docs = docs?.count ?? 0;
    }
    setCounts(next);
  }

  if (!me) {
    return (
      <Link href={me === null ? "/connexion" : "/espace"} prefetch={false} className={buttonVariants({ variant: "outline", size: "sm" })}>
        {t.common.nav.myspace}
      </Link>
    );
  }

  const name = [me.first_name, me.last_name].filter(Boolean).join(" ") || me.email;
  return (
    <DropdownMenu onOpenChange={loadCounts}>
      <DropdownMenuTrigger
        aria-label={a.open}
        className={cn(buttonVariants({ variant: "outline", size: "sm" }), "gap-1.5 data-popup-open:bg-wash")}
      >
        {t.common.nav.myspace}
        <ChevronDown className="size-4" aria-hidden />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-72 rounded-none p-0 ring-2">
        <div className="border-b-[3px] border-brand bg-wash px-3 py-2.5">
          <p className="truncate font-medium">{name}</p>
          <p className="field-label text-muted-foreground">{t.espace.role[me.role ?? "MEMBRE"]}</p>
        </div>
        <DropdownMenuGroup className="p-1">
          <DropdownMenuLabel className="field-label px-2 pt-1.5">{a.shortcuts}</DropdownMenuLabel>
          {shortcuts(me, counts).map((item) => <Row key={item.href + item.label} item={item} />)}
        </DropdownMenuGroup>
        <DropdownMenuSeparator className="my-0" />
        <DropdownMenuGroup className="p-1">
          <Row item={{ href: "/espace/profil", label: a.profile, icon: UserCircle }} />
          {me.membre_slug && <Row item={{ href: `/chercheurs/${me.membre_slug}`, label: a.publicPage, icon: ExternalLink }} />}
        </DropdownMenuGroup>
        <DropdownMenuSeparator className="my-0" />
        <DropdownMenuGroup className="p-1">
          <DropdownMenuItem onClick={() => logout()} className={cn(itemClass, "rounded-none")}>
            <LogOut /> {t.common.nav.logout}
          </DropdownMenuItem>
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
