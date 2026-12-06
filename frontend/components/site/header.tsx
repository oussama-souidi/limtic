import Link from "next/link";
import { Menu } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { t } from "@/messages/fr";
import { IsiLogo, LimticLogo } from "./logo";
import { navLinks } from "./nav-links";
import { NavLink, NavTab } from "./nav-link";
import { ThemeToggle } from "./theme-toggle";

export function Header() {
  return (
    <header className="bg-background">
      <div className="mx-auto flex max-w-(--shell) items-center gap-3 px-6 pt-6 pb-4 sm:gap-6">
        <Link href="/" aria-label={t.common.nav.home} className="shrink-0">
          <LimticLogo className="h-6 sm:h-9 lg:h-11" />
        </Link>
        <p className="font-display hidden max-w-sm text-xs leading-snug text-muted-foreground xl:block">
          {t.common.labFullName}
        </p>
        <div className="ml-auto flex items-center gap-1">
          <IsiLogo className="mr-3 hidden h-10 md:block" />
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
              <LimticLogo className="h-8" />
              <nav aria-label="Navigation principale" className="mt-6 flex flex-col border-t border-rule">
                {navLinks.map((l) => (
                  <NavLink key={l.href} href={l.href} also={l.also}>
                    {l.label}
                  </NavLink>
                ))}
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </div>
      <div className="mx-auto max-w-(--shell) px-6">
        <nav aria-label="Navigation principale" className="hidden items-end gap-1 lg:flex">
          {navLinks.map((l) => (
            <NavTab key={l.href} href={l.href} also={l.also}>
              {l.label}
            </NavTab>
          ))}
        </nav>
        <div className="h-[3px] bg-brand" />
      </div>
    </header>
  );
}
