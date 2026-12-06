// Back-office entries, grouped as the sidebar shows them.
import {
  BookOpen, CalendarDays, ClipboardList, FileChartColumn, Files, GraduationCap, LayoutDashboard,
  Layers, Mail, ScrollText, Settings, UserCircle, UserCog, Users,
} from "lucide-react";
import { t } from "@/messages/fr";
import { ADMINS, STAFF, type EspaceNavItem } from "./nav-types";

const n = t.espace.nav;

export const nav: EspaceNavItem[] = [
  { group: "mine", href: "/espace", label: n.dashboard, icon: LayoutDashboard, roles: ["MEMBRE", ...STAFF] },
  { group: "mine", href: "/espace/profil", label: n.profile, icon: UserCircle, roles: ["MEMBRE", ...STAFF] },
  { group: "mine", href: "/espace/publications", label: n.publications, icon: BookOpen, roles: ["CHERCHEUR"] },
  { group: "mine", href: "/espace/encadrements", label: n.supervisions, icon: GraduationCap, roles: ["CHERCHEUR"] },
  { group: "mine", href: "/espace/mes-fiches", label: n.myRecords, icon: ClipboardList, roles: ["CHERCHEUR"] },
  { group: "mine", href: "/espace/documents", label: t.documents.admin.title, icon: Files, roles: ["CHERCHEUR"] },
  { group: "lab", href: "/espace/publications", label: n.publications, icon: BookOpen, roles: ADMINS },
  { group: "lab", href: "/espace/encadrements", label: n.supervisions, icon: GraduationCap, roles: ADMINS },
  { group: "lab", href: "/espace/membres", label: n.members, icon: Users, roles: ADMINS },
  { group: "lab", href: "/espace/axes", label: n.axes, icon: Layers, roles: ADMINS },
  { group: "lab", href: "/espace/documents", label: t.documents.admin.title, icon: Files, roles: ADMINS },
  { group: "lab", href: "/espace/evenements", label: t.events.admin.title, icon: CalendarDays, roles: ADMINS },
  { group: "lab", href: "/espace/messages", label: t.contact.admin.title, icon: Mail, roles: ADMINS },
  { group: "campaign", href: "/espace/rapports", label: n.reports, icon: FileChartColumn, roles: ADMINS },
  { group: "admin", href: "/espace/comptes", label: n.accounts, icon: UserCog, roles: ADMINS },
  { group: "admin", href: "/espace/journal", label: n.audit, icon: ScrollText, roles: ["SUPER_ADMIN"] },
  { group: "admin", href: "/espace/parametres", label: n.settings, icon: Settings, roles: ["SUPER_ADMIN"] },
];
