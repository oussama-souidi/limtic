import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { MemberCard } from "@/components/site/member-card";
import { PageHeader } from "@/components/site/page-header";
import { PublicationItem } from "@/components/site/publication-item";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

async function getAxe(slug: string) {
  return (await api.GET("/api/axes/{slug}/", { params: { path: { slug } } })).data;
}

export async function generateMetadata({ params }: PageProps<"/axes/[slug]">): Promise<Metadata> {
  return { title: (await getAxe((await params).slug))?.intitule ?? t.common.nav.axes };
}

export default async function AxePage({ params }: PageProps<"/axes/[slug]">) {
  const { slug } = await params;
  const [axe, pubs] = await Promise.all([
    getAxe(slug),
    api.GET("/api/publications/", { params: { query: { axe: slug, page_size: 10, ordering: "-annee" } } }),
  ]);
  if (!axe) notFound();
  const a = t.public.axes;
  const leads = new Set(axe.responsables.map((r) => r.id));
  return (
    <div className="flex flex-col gap-10">
      <PageHeader title={axe.intitule} description={axe.description} />
      <section aria-labelledby="membres">
        <h2 id="membres" className="text-xl font-semibold">{a.members}</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[...axe.membres].sort((x, y) => Number(leads.has(y.id)) - Number(leads.has(x.id))).map((m) => (
            <div key={m.id} className="relative">
              <MemberCard m={{ ...m, axes: [], categorie_label: "", specialite: leads.has(m.id) ? a.leads : "", statut: "ACTIF", est_directeur: false }} />
            </div>
          ))}
        </div>
      </section>
      <section aria-labelledby="pubs">
        <div className="flex items-baseline justify-between">
          <h2 id="pubs" className="text-xl font-semibold">{a.publications}</h2>
          <Link href={`/publications?axe=${axe.slug}`} className="text-sm text-brand-ink hover:underline">{a.seeAllPubs}</Link>
        </div>
        <div className="divide-y">{pubs.data?.results.map((p) => <PublicationItem key={p.id} pub={p} />)}</div>
      </section>
    </div>
  );
}
