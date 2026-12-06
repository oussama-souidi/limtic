"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { buttonVariants } from "@/components/ui/button";
import { PageHeader } from "@/components/site/page-header";
import { SectionHead } from "@/components/site/section-head";
import { StatusBadge } from "@/components/espace/status-badge";
import { useMe } from "@/lib/auth";
import { get } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { categoryLabel, publicationTypes } from "@/lib/labels";
import { t } from "@/messages/fr";

type Dashboard = Schemas["Dashboard"];
const typeLabel = Object.fromEntries(publicationTypes);
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" });

/** Ruled section, same language as the public catalogue: no boxes. */
function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <SectionHead title={title} />
      {children}
    </section>
  );
}

/** A count as a ruled row with its mono code, like the home page holdings. */
function CountRow({ code, label, value }: { code: string; label: string; value: number }) {
  return (
    <div className="flex items-baseline gap-3 border-b border-rule py-2">
      <dt className="flex flex-1 items-baseline gap-3">
        <span className="cote w-7">{code}</span>
        <span className="text-sm">{label}</span>
      </dt>
      <dd className="font-display text-lg font-medium tabular-nums">{value}</dd>
    </div>
  );
}

const empty = "border-b border-rule py-3 text-sm text-muted-foreground";
const row = "border-b border-rule py-3 text-sm";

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
        <div className="grid gap-x-10 gap-y-10 lg:grid-cols-2">
          <Panel title={b.pubsByType}>
            <dl>
              {Object.entries(d.publications_par_type).map(([k, v]) => (
                <CountRow key={k} code={k.slice(0, 3)} label={typeLabel[k] ?? k} value={v} />
              ))}
            </dl>
          </Panel>
          <Panel title={b.members}>
            <dl>
              {Object.entries(d.membres_par_categorie).map(([k, v]) => (
                <CountRow key={k} code={k.slice(0, 2)} label={categoryLabel[k] ?? k} value={v} />
              ))}
              <CountRow code="TH" label={b.thesesInProgress} value={d.theses_en_cours} />
            </dl>
          </Panel>
          {d.theses_en_depassement.length > 0 && (
            <Panel title={`${b.overrun} (${d.theses_en_depassement.length})`}>
              <p className="mb-2 text-xs text-muted-foreground">{b.overrunHelp}</p>
              <ul>
                {d.theses_en_depassement.map((e) => (
                  <li key={e.id} className={`${row} grid grid-cols-[6rem_1fr] gap-x-3`}>
                    <span className="cote">{t.espace.supervisions.year(Number(e.statut))}</span>
                    <span className="min-w-0">
                      <Link href="/espace/encadrements" className="font-bold hover:underline">{e.titre}</Link>
                      <span className="block text-xs text-muted-foreground">{e.detail}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
          {admin && (
            <Panel title={`${b.toValidate} (${d.a_valider.length})`}>
              {d.a_valider.length === 0 ? <p className={empty}>{b.nothingToValidate}</p> : (
                <ul>
                  {d.a_valider.map((p) => (
                    <li key={p.id} className={`${row} flex items-start justify-between gap-3`}>
                      <span className="min-w-0">
                        <Link href={`/espace/publications/${p.id}`} className="font-bold hover:underline">{p.titre}</Link>
                        <span className="block text-xs text-muted-foreground">{p.detail}</span>
                      </span>
                      <StatusBadge statut={p.statut} />
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          )}
          <Panel title={b.myDrafts}>
            {d.mes_brouillons.length === 0 ? <p className={empty}>{b.noDrafts}</p> : (
              <ul>
                {d.mes_brouillons.map((p) => (
                  <li key={p.id} className={`${row} flex items-start justify-between gap-3`}>
                    <Link href={`/espace/publications/${p.id}`} className="font-bold hover:underline">{p.titre}</Link>
                    <StatusBadge statut={p.statut} />
                  </li>
                ))}
              </ul>
            )}
          </Panel>
          <Panel title={b.upcoming}>
            {d.evenements_a_venir.length === 0 ? <p className={empty}>{b.noEvents}</p> : (
              <ul>
                {d.evenements_a_venir.map((ev) => (
                  <li key={ev.id} className={`${row} grid grid-cols-[6rem_1fr] gap-x-3`}>
                    <span className="cote">{dt.format(new Date(ev.date))}</span>
                    <span><span className="font-bold">{ev.titre}</span><span className="block text-xs text-muted-foreground">{ev.detail}</span></span>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
          {admin && d.dernieres_modifications.length > 0 && (
            <Panel title={b.recent}>
              <ul>
                {d.dernieres_modifications.map((a) => (
                  <li key={a.id} className={`${row} grid grid-cols-[6rem_1fr] gap-x-3`}>
                    <span className="cote">{dt.format(new Date(a.date))}</span>
                    <span className="min-w-0">
                      <span className="field-label mr-2">{a.statut}</span>
                      <span className="break-words">{a.titre}</span>
                      <span className="block text-xs text-muted-foreground">{a.detail}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </div>
      )}
    </div>
  );
}
