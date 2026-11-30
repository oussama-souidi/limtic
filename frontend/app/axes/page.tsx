import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/site/page-header";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.public.axes.title };

export default async function AxesPage() {
  const { data: axes } = await api.GET("/api/axes/");
  const a = t.public.axes;
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={a.title} description={a.intro} />
      <div className="grid gap-4 md:grid-cols-2">
        {axes?.map((axe) => (
          <Link key={axe.id} href={`/axes/${axe.slug}`} className="flex flex-col gap-2 rounded-lg border bg-card p-5 outline-none transition-colors hover:border-primary/50 focus-visible:ring-3 focus-visible:ring-ring/50">
            <h2 className="font-sans text-lg font-semibold">{axe.intitule}</h2>
            <p className="text-sm text-muted-foreground">{axe.description}</p>
            <p className="mt-auto text-xs text-muted-foreground">
              {t.public.home.members(axe.nb_membres)} · {t.public.publications.count(axe.nb_publications)}
            </p>
          </Link>
        ))}
      </div>
    </div>
  );
}
