import type { Metadata } from "next";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: `${t.espace.nav.publications} · ${t.espace.title}` };

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
