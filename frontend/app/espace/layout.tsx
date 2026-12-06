import type { Metadata } from "next";
import { EspaceShell } from "@/components/espace/shell";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.espace.title };

export default function EspaceLayout({ children }: LayoutProps<"/espace">) {
  return <EspaceShell>{children}</EspaceShell>;
}
