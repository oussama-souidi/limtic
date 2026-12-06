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
    <div className="flex flex-col gap-2">
      <PageHeader title={a.title} description={a.intro} />
      <ol>
        {axes?.map((axe, i) => (
          <li key={axe.id} className="border-b border-rule">
            <Link
              href={`/axes/${axe.slug}`}
              className="group grid gap-x-6 gap-y-1 py-6 outline-none focus-visible:bg-wash md:grid-cols-[9.5rem_1fr_auto]"
            >
              <span className="cote">AX·{String(i + 1).padStart(2, "0")}</span>
              <div className="min-w-0">
                <h2 className="font-sans text-xl font-bold tracking-normal group-hover:underline">{axe.intitule}</h2>
                <p className="mt-2 max-w-[65ch] text-muted-foreground">{axe.description}</p>
              </div>
              <span className="field-label flex gap-4 text-muted-foreground md:flex-col md:gap-1 md:text-right">
                <span>{t.public.home.members(axe.nb_membres)}</span>
                <span>{t.public.publications.count(axe.nb_publications)}</span>
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}
