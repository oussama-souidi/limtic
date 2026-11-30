import Link from "next/link";
import { Menu } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { t } from "@/messages/fr";
import { navLinks } from "./nav-links";
import { NavLink } from "./nav-link";
import { ThemeToggle } from "./theme-toggle";

export function Header() {
  return (
    <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4">
        <Link href="/" className="flex items-baseline gap-2" aria-label={t.common.nav.home}>
          <span className="font-heading text-xl font-semibold text-primary">
            {t.common.labName}
          </span>
          <span className="hidden text-xs text-muted-foreground lg:inline">ISI · UTM</span>
        </Link>
        <nav aria-label="Navigation principale" className="hidden flex-1 gap-1 md:flex">
          {navLinks.map((l) => (
            <NavLink key={l.href} href={l.href}>
              {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-1">
          <ThemeToggle />
          <Link href="/espace" prefetch={false} className={buttonVariants({ variant: "outline", size: "sm" })}>
            {t.common.nav.myspace}
          </Link>
          <Sheet>
            <SheetTrigger
              render={
                <button
                  className={buttonVariants({ variant: "ghost", size: "icon", className: "md:hidden" })}
                  aria-label={t.common.nav.menu}
                />
              }
            >
              <Menu />
            </SheetTrigger>
            <SheetContent side="right" className="p-6">
              <SheetTitle>{t.common.labName}</SheetTitle>
              <nav className="mt-4 flex flex-col gap-1">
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
    </header>
  );
}
