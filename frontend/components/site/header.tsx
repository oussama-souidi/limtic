import Link from "next/link";
import { Menu } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { t } from "@/messages/fr";
import { Wordmark } from "./logo";
import { navLinks } from "./nav-links";
import { NavLink, NavTab } from "./nav-link";
import { ThemeToggle } from "./theme-toggle";

export function Header() {
  return (
    <header className="bg-background">
      <div className="mx-auto flex max-w-6xl items-center gap-6 px-6 pt-6 pb-4">
        <Link href="/" aria-label={t.common.nav.home}>
          <Wordmark name={t.common.labName} />
        </Link>
        <p className="font-display hidden max-w-sm text-xs leading-snug text-muted-foreground lg:block">
          {t.common.labFullName} · {t.common.institution}
        </p>
        <div className="ml-auto flex items-center gap-1">
          <ThemeToggle />
          <Link href="/espace" prefetch={false} className={buttonVariants({ variant: "outline", size: "sm" })}>
            {t.common.nav.myspace}
          </Link>
          <Sheet>
            <SheetTrigger
              render={
                <button
                  className={buttonVariants({ variant: "ghost", size: "icon", className: "lg:hidden" })}
                  aria-label={t.common.nav.menu}
                />
              }
            >
              <Menu />
            </SheetTrigger>
            <SheetContent side="right" className="p-6">
              <SheetTitle className="sr-only">{t.common.nav.menu}</SheetTitle>
              <Wordmark name={t.common.labName} />
              <nav aria-label="Navigation principale" className="mt-6 flex flex-col border-t border-rule">
                {navLinks.map((l) => (
                  <NavLink key={l.href} href={l.href}>
                    {l.label}
                  </NavLink>
                ))}
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </div>
      <div className="mx-auto max-w-6xl px-6">
        <nav aria-label="Navigation principale" className="hidden items-end gap-1 lg:flex">
          {navLinks.map((l) => (
            <NavTab key={l.href} href={l.href}>
              {l.label}
            </NavTab>
          ))}
        </nav>
        <div className="h-[3px] bg-brand" />
      </div>
    </header>
  );
}
