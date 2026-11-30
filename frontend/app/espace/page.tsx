"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { buttonVariants } from "@/components/ui/button";
import { PageHeader } from "@/components/site/page-header";
import { StatusBadge } from "@/components/espace/status-badge";
import { useMe } from "@/lib/auth";
import { get } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { categoryLabel, publicationTypes } from "@/lib/labels";
import { t } from "@/messages/fr";

type Dashboard = Schemas["Dashboard"];
const typeLabel = Object.fromEntries(publicationTypes);
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" });

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-lg border bg-card p-4">
      <h2 className="mb-3 font-sans text-base font-semibold">{title}</h2>
      {children}
    </section>
  );
}

export default function EspacePage() {
  const me = useMe();
  const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const [d, setD] = useState<Dashboard | null>(null);
  useEffect(() => { get<Dashboard>("/api/gestion/tableau-de-bord/").then(setD); }, []);
  const e = t.espace;
  const b = e.dashboard;
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={e.welcome(me.first_name || me.email)} description={e.role[me.role ?? "MEMBRE"]}>
        {me.membre_slug && <Link href={`/chercheurs/${me.membre_slug}`} className={buttonVariants({ variant: "outline" })}>{e.myProfile}</Link>}
      </PageHeader>
      {d && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Panel title={b.pubsByType}>
            <dl className="grid grid-cols-2 gap-2 text-sm">
              {Object.entries(d.publications_par_type).map(([k, v]) => (
                <div key={k} className="flex justify-between rounded bg-muted/50 px-3 py-2"><dt>{typeLabel[k] ?? k}</dt><dd className="font-semibold tabular-nums">{v}</dd></div>
              ))}
            </dl>
          </Panel>
          <Panel title={b.members}>
            <dl className="grid grid-cols-2 gap-2 text-sm">
              {Object.entries(d.membres_par_categorie).map(([k, v]) => (
                <div key={k} className="flex justify-between rounded bg-muted/50 px-3 py-2"><dt>{categoryLabel[k] ?? k}</dt><dd className="font-semibold tabular-nums">{v}</dd></div>
              ))}
              <div className="flex justify-between rounded bg-muted/50 px-3 py-2"><dt>{b.thesesInProgress}</dt><dd className="font-semibold tabular-nums">{d.theses_en_cours}</dd></div>
            </dl>
          </Panel>
          {admin && (
            <Panel title={`${b.toValidate} (${d.a_valider.length})`}>
              {d.a_valider.length === 0 ? <p className="text-sm text-muted-foreground">{b.nothingToValidate}</p> : (
                <ul className="flex flex-col divide-y text-sm">
                  {d.a_valider.map((p) => <li key={p.id} className="py-2"><Link href={`/espace/publications/${p.id}`} className="hover:underline">{p.titre}</Link><span className="block text-xs text-muted-foreground">{p.detail}</span></li>)}
                </ul>
              )}
            </Panel>
          )}
          <Panel title={b.myDrafts}>
            {d.mes_brouillons.length === 0 ? <p className="text-sm text-muted-foreground">{b.noDrafts}</p> : (
              <ul className="flex flex-col divide-y text-sm">
                {d.mes_brouillons.map((p) => (
                  <li key={p.id} className="flex items-center justify-between gap-2 py-2">
                    <Link href={`/espace/publications/${p.id}`} className="hover:underline">{p.titre}</Link>
                    <StatusBadge statut={p.statut} />
                  </li>
                ))}
              </ul>
            )}
          </Panel>
          <Panel title={b.upcoming}>
            {d.evenements_a_venir.length === 0 ? <p className="text-sm text-muted-foreground">{b.noEvents}</p> : (
              <ul className="flex flex-col divide-y text-sm">
                {d.evenements_a_venir.map((ev) => <li key={ev.id} className="py-2">{ev.titre}<span className="block text-xs text-muted-foreground">{dt.format(new Date(ev.date))} · {ev.detail}</span></li>)}
              </ul>
            )}
          </Panel>
          {admin && d.dernieres_modifications.length > 0 && (
            <Panel title={b.recent}>
              <ul className="flex flex-col divide-y text-sm">
                {d.dernieres_modifications.map((a) => <li key={a.id} className="py-2"><span className="font-medium">{a.statut}</span> — {a.titre}<span className="block text-xs text-muted-foreground">{dt.format(new Date(a.date))} · {a.detail}</span></li>)}
              </ul>
            </Panel>
          )}
        </div>
      )}
    </div>
  );
}
