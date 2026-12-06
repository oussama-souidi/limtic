// Dev A owns this file: back-office entries for Part 1 (members, publications…) and Part 2 (rapport).
import { BookOpen, FileText, GraduationCap, LayoutDashboard, Layers, ScrollText, Settings, UserCircle, UserCog, Users } from "lucide-react";
import { t } from "@/messages/fr";
import { ADMINS, STAFF, type EspaceNavItem } from "./nav-types";

const n = t.espace.nav;

export const navA: EspaceNavItem[] = [
  { href: "/espace", label: n.dashboard, icon: LayoutDashboard, roles: ["MEMBRE", ...STAFF] },
  { href: "/espace/profil", label: n.profile, icon: UserCircle, roles: STAFF },
  { href: "/espace/publications", label: n.publications, icon: BookOpen, roles: STAFF },
  { href: "/espace/encadrements", label: n.supervisions, icon: GraduationCap, roles: STAFF },
  { href: "/espace/membres", label: n.members, icon: Users, roles: ADMINS },
  { href: "/espace/axes", label: n.axes, icon: Layers, roles: ADMINS },
  { href: "/espace/rapports", label: n.reports, icon: FileText, roles: ADMINS },
  { href: "/espace/mes-fiches", label: n.myRecords, icon: FileText, roles: ["CHERCHEUR"] },
  { href: "/espace/comptes", label: n.accounts, icon: UserCog, roles: ["SUPER_ADMIN"] },
  { href: "/espace/journal", label: n.audit, icon: ScrollText, roles: ["SUPER_ADMIN"] },
  { href: "/espace/parametres", label: n.settings, icon: Settings, roles: ["SUPER_ADMIN"] },
];
