import Link from "next/link";
import { t } from "@/messages/fr";
import { navLinks } from "./nav-links";

export function Footer() {
  return (
    <footer className="mt-16 border-t bg-muted/40">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 md:grid-cols-3">
        <div className="md:col-span-2">
          <p className="font-heading text-lg font-semibold">{t.common.labName}</p>
          <p className="mt-1 max-w-prose text-sm text-muted-foreground">{t.common.labFullName}</p>
          <p className="mt-1 text-sm text-muted-foreground">{t.common.institution}</p>
        </div>
        <nav aria-label="Pied de page" className="flex flex-col gap-2 text-sm">
          {navLinks.map((l) => (
            <Link key={l.href} href={l.href} className="text-muted-foreground hover:text-foreground">
              {l.label}
            </Link>
          ))}
        </nav>
      </div>
      <p className="border-t py-4 text-center text-xs text-muted-foreground">
        © {new Date().getFullYear()} {t.common.labName}. {t.common.footer.rights}
      </p>
    </footer>
  );
}
