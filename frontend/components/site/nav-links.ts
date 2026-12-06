import { t } from "@/messages/fr";

/** Public navigation. `also`: pages without a tab of their own that light up this one. */
export const navLinks = [
  { href: "/", label: t.common.nav.home, also: [] },
  { href: "/chercheurs", label: t.common.nav.researchers, also: ["/directeur"] },
  { href: "/publications", label: t.common.nav.publications, also: ["/statistiques"] },
  { href: "/axes", label: t.common.nav.axes, also: ["/thematiques"] },
  { href: "/evenements", label: t.common.nav.events, also: [] },
  { href: "/recherche", label: t.common.nav.search, also: ["/questions", "/documents"] },
  { href: "/contact", label: t.common.nav.contact, also: [] },
] as const;

/** Secondary pages, listed in the footer. */
export const moreLinks = [
  { href: "/statistiques", label: t.common.nav.stats },
  { href: "/questions", label: t.common.nav.ask },
  { href: "/thematiques", label: t.common.nav.themes },
  { href: "/directeur", label: t.common.nav.director },
] as const;
