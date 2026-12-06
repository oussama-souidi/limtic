import Link from "next/link";
import { t } from "@/messages/fr";
import { IsiLogo, LogoMark } from "./logo";
import { moreLinks, navLinks } from "./nav-links";

export function Footer() {
  return (
    <footer className="mx-auto mt-20 w-full max-w-(--shell) px-6">
      <div className="grid gap-8 border-t border-foreground py-10 md:grid-cols-[1fr_2fr]">
        <div className="flex items-start gap-3">
          <LogoMark className="h-6" />
          <div>
            <p className="font-display text-lg leading-none font-medium lowercase">{t.common.labName}</p>
            <p className="mt-2 max-w-sm text-sm text-muted-foreground">{t.common.labFullName}</p>
            <p className="mt-1 text-sm text-muted-foreground">{t.common.institution}</p>
            <IsiLogo className="mt-4 h-9" />
          </div>
        </div>
        <nav aria-label="Pied de page" className="grid grid-cols-2 content-start gap-x-8 gap-y-2 text-sm sm:grid-cols-3">
          {[...navLinks, ...moreLinks].map((l) => (
            <Link key={l.href} href={l.href} className="text-muted-foreground hover:text-foreground hover:underline">
              {l.label}
            </Link>
          ))}
        </nav>
      </div>
      <p className="field-label border-t border-rule pt-4 pb-20 text-muted-foreground">
        © {new Date().getFullYear()} {t.common.labName} · {t.common.footer.rights}
      </p>
    </footer>
  );
}
