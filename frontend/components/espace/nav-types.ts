import type { LucideIcon } from "lucide-react";
import type { Me } from "@/lib/api/types";

export type Role = NonNullable<Me["role"]>;
export type NavGroup = "mine" | "lab" | "campaign" | "admin";
export type EspaceNavItem = {
  group: NavGroup;
  href: string;
  label: string;
  icon: LucideIcon;
  /** Roles that see this entry. Django still enforces permissions server-side. */
  roles: readonly Role[];
};

export const ADMINS = ["ADMIN", "SUPER_ADMIN"] as const satisfies readonly Role[];
export const STAFF = ["CHERCHEUR", "ADMIN", "SUPER_ADMIN"] as const satisfies readonly Role[];
