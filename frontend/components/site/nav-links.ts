import { t } from "@/messages/fr";

/** Public navigation. Dev B: uncomment events/search/contact when the pages exist. */
export const navLinks = [
  { href: "/", label: t.common.nav.home },
  { href: "/chercheurs", label: t.common.nav.researchers },
  { href: "/publications", label: t.common.nav.publications },
  // { href: "/axes", label: t.common.nav.axes },          // Dev A
  // { href: "/evenements", label: t.common.nav.events },  // Dev B
  // { href: "/recherche", label: t.common.nav.search },   // Dev B
  // { href: "/contact", label: t.common.nav.contact },    // Dev B
] as const;
