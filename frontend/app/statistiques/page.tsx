import type { Metadata } from "next";
import { BarChart } from "@/components/site/bar-chart";
import { PageHeader } from "@/components/site/page-header";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.public.stats.title };

export default async function StatsPage() {
  const { data } = await api.GET("/api/statistiques/");
  const s = t.public.stats;
  if (!data) return <p className="py-12 text-center text-muted-foreground">{t.common.states.error}</p>;
  return (
    <div className="flex flex-col gap-12">
      <PageHeader title={s.title} description={s.description} />
      <BarChart id="per-year" title={s.perYear} rows={data.publications_par_annee} columns />
      <div className="grid gap-12 md:grid-cols-2">
        <BarChart id="per-type" title={s.perType} rows={data.publications_par_type} />
        <BarChart id="per-quartile" title={s.perQuartile} rows={data.publications_par_classement.filter((r) => r.cle.startsWith("Q") && r.nombre > 0)} />
        <BarChart id="per-core" title={s.perCore} rows={data.publications_par_classement.filter((r) => !r.cle.startsWith("Q") && r.nombre > 0)} />
        <BarChart id="per-axis" title={s.perAxis} rows={data.publications_par_axe} />
        <BarChart id="defences" title={s.defences} rows={data.soutenances_par_annee} columns />
      </div>
    </div>
  );
}
