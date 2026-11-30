import type { Metadata } from "next";
import { Inter, Source_Serif_4 } from "next/font/google";
import { Footer } from "@/components/site/footer";
import { Header } from "@/components/site/header";
import { ThemeProvider } from "@/components/site/theme-provider";
import { Toaster } from "@/components/ui/sonner";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";
import "./globals.css";

const sans = Inter({ variable: "--font-sans", subsets: ["latin"] });
const serif = Source_Serif_4({ variable: "--font-serif", subsets: ["latin"] });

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
  };
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr" suppressHydrationWarning className={`${sans.variable} ${serif.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <ThemeProvider>
          <a
            href="#contenu"
            className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-background focus:px-4 focus:py-2"
          >
            {t.common.nav.skip}
          </a>
          <Header />
          <main id="contenu" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
            {children}
          </main>
          <Footer />
          <Toaster />
        </ThemeProvider>
      </body>
    </html>
  );
}
