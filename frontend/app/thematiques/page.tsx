import type { Metadata } from "next";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { PageHeader } from "@/components/site/page-header";
import { sessionHeaders } from "@/components/documents/session";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.documents.themes.title };

export default async function ThemesPage() {
  const { data } = await api.GET("/api/themes/", { headers: await sessionHeaders() });
  const th = t.documents.themes;
  if (!data) return <p className="py-12 text-center text-muted-foreground">{t.common.states.error}</p>;
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title={th.title} description={th.description} />
      <div className="grid gap-4 md:grid-cols-2">
        {data.axes.map((axe) => (
          <Card key={axe.slug}>
            <CardHeader>
              <CardTitle>
                <Link href={`/recherche?axe=${axe.slug}`} className="hover:underline">
                  {axe.intitule}
                </Link>
              </CardTitle>
              <CardDescription>{th.documents(axe.nombre)}</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-3 text-sm">
              {axe.description && <p className="text-muted-foreground">{axe.description}</p>}
              {axe.recents.length > 0 && (
                <div>
                  <h3 className="mb-1 font-medium">{th.recent}</h3>
                  <ul className="flex flex-col gap-1">
                    {axe.recents.map((d) => (
                      <li key={d.id}>
                        <Link href={`/documents/${d.id}`} className="text-primary hover:underline">
                          {d.titre}
                        </Link>{" "}
                        <span className="text-muted-foreground">{d.annee}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
      {data.mots_cles.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="text-xl font-semibold">{th.keywords}</h2>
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
