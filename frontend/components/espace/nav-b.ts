// Dev B owns this file: back-office entries for Part 3 (documents, lexique) and events / contact.
import { CalendarDays, FileText, Mail } from "lucide-react";
import { t } from "@/messages/fr";
import { ADMINS, STAFF, type EspaceNavItem } from "./nav-types";

export const navB: EspaceNavItem[] = [
  { href: "/espace/documents", label: t.documents.admin.title, icon: FileText, roles: STAFF },
  { href: "/espace/evenements", label: t.events.admin.title, icon: CalendarDays, roles: ADMINS },
  { href: "/espace/messages", label: t.contact.admin.title, icon: Mail, roles: ADMINS },
];
