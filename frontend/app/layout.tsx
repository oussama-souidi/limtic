import type { Metadata } from "next";
import { Atkinson_Hyperlegible_Next, Jost, Red_Hat_Mono } from "next/font/google";
import { ChatBubble } from "@/components/documents/chat-bubble";
import { Footer } from "@/components/site/footer";
import { Header } from "@/components/site/header";
import { ThemeProvider } from "@/components/site/theme-provider";
import { Toaster } from "@/components/ui/sonner";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";
import "./globals.css";

// Catalogue type: Atkinson Hyperlegible for reading, Jost for labels and titles,
// Red Hat Mono only for call numbers and data.
// Next ships no fallback metrics for this font: use a plain system fallback instead.
const sans = Atkinson_Hyperlegible_Next({
  variable: "--font-sans",
  subsets: ["latin"],
  adjustFontFallback: false,
  fallback: ["system-ui", "Arial", "sans-serif"],
});
const display = Jost({ variable: "--font-display", subsets: ["latin"] });
const mono = Red_Hat_Mono({ variable: "--font-mono", subsets: ["latin"] });

// Every page reads live data from the API, which is not reachable at build time.
export const dynamic = "force-dynamic";

export async function generateMetadata(): Promise<Metadata> {
  // SEO fields are editable in /espace/parametres (§4.3.6); fall back to static strings.
  const { data: s } = await api.GET("/api/parametres/").catch(() => ({ data: undefined }));
  const name = s?.nom_labo || t.common.labName;
  return {
    title: { default: s?.seo_titre || `${name} — ISI`, template: `%s · ${name}` },
    description: s?.seo_description || s?.nom_complet || t.common.labFullName,
    keywords: s?.seo_mots_cles || undefined,
    alternates: { types: { "application/rss+xml": [{ url: "/api/actualites/rss/", title: t.public.home.rss }] } },
  };
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr" suppressHydrationWarning className={`${sans.variable} ${display.variable} ${mono.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <ThemeProvider>
          <a
            href="#contenu"
            className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:bg-brand focus:text-on-brand focus:px-4 focus:py-2"
          >
            {t.common.nav.skip}
          </a>
          <Header />
          <main id="contenu" className="mx-auto w-full max-w-(--shell) flex-1 px-6 py-10">
            {children}
          </main>
          <Footer />
          <ChatBubble />
          {/* Lifted above the floating chat bubble (bottom right). */}
          <Toaster offset={{ bottom: "6.5rem" }} />
        </ThemeProvider>
      </body>
    </html>
  );
}
