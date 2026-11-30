// Dev A owns this file: back-office entries for Part 1 (members, publications…) and Part 2 (rapport).
import { LayoutDashboard } from "lucide-react";
import type { EspaceNavItem } from "./nav-types";

export const navA: EspaceNavItem[] = [
  { href: "/espace", label: "Tableau de bord", icon: LayoutDashboard, roles: ["MEMBRE", "CHERCHEUR", "ADMIN", "SUPER_ADMIN"] },
];
