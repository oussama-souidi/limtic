import type { Metadata } from "next";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { PageHeader } from "@/components/site/page-header";
import { SectionHead } from "@/components/site/section-head";
import { sessionHeaders } from "@/components/documents/session";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.documents.themes.title };

export default async function ThemesPage() {
  const { data } = await api.GET("/api/themes/", { headers: await sessionHeaders() });
  const th = t.documents.themes;
  if (!data) return <p className="py-12 text-center text-muted-foreground">{t.common.states.error}</p>;
  return (
    <div className="flex flex-col gap-10">
      <PageHeader title={th.title} description={th.description} />
      <ol>
        {data.axes.map((axe, i) => (
          <li key={axe.slug} className="grid gap-x-6 gap-y-2 border-b border-rule py-6 md:grid-cols-[9.5rem_1fr]">
            <p className="cote">
              AX·{String(i + 1).padStart(2, "0")}
              <span className="block font-sans text-xs font-normal text-muted-foreground">{th.documents(axe.nombre)}</span>
            </p>
            <div className="min-w-0">
              <h2 className="font-sans text-xl font-bold tracking-normal">
                <Link href={`/recherche?axe=${axe.slug}`} className="hover:underline">
                  {axe.intitule}
                </Link>
              </h2>
              {axe.description && <p className="mt-2 max-w-measure text-muted-foreground">{axe.description}</p>}
              {axe.recents.length > 0 && (
                <div className="mt-4">
                  <h3 className="field-label text-muted-foreground">{th.recent}</h3>
                  <ul className="mt-1">
                    {axe.recents.map((d) => (
                      <li key={d.id} className="flex items-baseline gap-3 border-b border-rule py-1.5 text-sm last:border-0">
                        <span className="cote w-10 shrink-0">{d.annee}</span>
                        <Link href={`/documents/${d.id}`} className="hover:underline">
                          {d.titre}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </li>
        ))}
      </ol>
      {data.mots_cles.length > 0 && (
        <section className="flex flex-col gap-4">
          <SectionHead title={th.keywords} />
          <div className="flex flex-wrap gap-2">
            {data.mots_cles.map((m) => (
              <Badge key={m.libelle} variant="secondary" render={<Link href={`/recherche?q=${encodeURIComponent(`"${m.libelle}"`)}`} />}>
                {m.libelle} · {m.nombre}
              </Badge>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
