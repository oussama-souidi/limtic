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

type Item = Dashboard["a_valider"][number];

/** A row of work: kind label, linked title, detail line, workflow stamp. */
function WorkRow({ x }: { x: Item }) {
  const b = t.espace.dashboard;
  const returned = x.statut === "BROUILLON" && x.detail && x.type !== "document";
  return (
    <li className={`${row} flex items-start justify-between gap-3`}>
      <span className="min-w-0">
        <span className="field-label mr-2 text-muted-foreground">{b.kinds[x.type as keyof typeof b.kinds] ?? x.type}</span>
        <Link href={x.lien} className="font-bold hover:underline">{x.titre}</Link>
        {x.detail && (
          <span className={`block text-xs ${returned ? "text-destructive" : "text-muted-foreground"}`}>
            {returned && b.returned}{x.detail}
          </span>
        )}
      </span>
      <StatusBadge statut={x.statut} />
    </li>
  );
}

export default function EspacePage() {
  const me = useMe();
  const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const researcher = me.role === "CHERCHEUR";
  const [d, setD] = useState<Dashboard | null>(null);
  useEffect(() => { get<Dashboard>("/api/gestion/tableau-de-bord/").then(setD); }, []);
  const e = t.espace;
  const b = e.dashboard;
  const c = d?.campagne;
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={e.welcome(me.first_name || me.email)} description={e.role[me.role ?? "MEMBRE"]}>
        {me.membre_slug && <Link href={`/chercheurs/${me.membre_slug}`} className={buttonVariants({ variant: "outline" })}>{e.myProfile}</Link>}
      </PageHeader>
      {c && (researcher || admin) && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-l-4 border-brand bg-wash px-4 py-3">
          <p className="text-sm">
            <span className="font-semibold">{b.campaign(c.annee, c.statut_label)}</span>
            {c.date_echeance && <span className="text-muted-foreground"> · {b.deadline(dt.format(new Date(c.date_echeance)))}</span>}
          </p>
          <Link
            href={admin ? `/espace/rapports/${c.annee}` : "/espace/mes-fiches"}
            className={buttonVariants({ variant: "outline", size: "sm" })}
          >
            {admin ? b.campaignAdmin : b.campaignMine}
          </Link>
        </div>
      )}
      {d && (
        <div className="grid gap-x-10 gap-y-10 lg:grid-cols-2">
          {me.role === "MEMBRE" && (
            <Panel title={b.memberTitle}>
              <p className="max-w-measure py-3 text-sm">{b.memberText}</p>
              <Link href="/recherche" className={buttonVariants({ variant: "outline", size: "sm" })}>{b.memberSearch}</Link>
            </Panel>
          )}
          {admin && (
            <Panel title={`${b.toValidate} (${d.a_valider.length})`}>
              {d.a_valider.length === 0 ? <p className={empty}>{b.nothingToValidate}</p> : (
                <ul>{d.a_valider.map((x) => <WorkRow key={`${x.type}-${x.id}`} x={x} />)}</ul>
              )}
            </Panel>
          )}
          {researcher && (
            <Panel title={`${b.todo} (${d.mes_elements.length})`}>
              {d.mes_elements.length === 0 ? <p className={empty}>{b.nothingTodo}</p> : (
                <ul>{d.mes_elements.map((x) => <WorkRow key={`${x.type}-${x.id}`} x={x} />)}</ul>
              )}
            </Panel>
          )}
          {researcher && Object.keys(d.mes_compteurs).length > 0 && (
            <Panel title={b.myCounts}>
              <dl>
                {Object.entries(d.mes_compteurs).map(([k, v]) => (
                  <CountRow key={k} code={k.slice(0, 3).toUpperCase()} label={b.counts[k as keyof typeof b.counts] ?? k} value={v} />
                ))}
              </dl>
            </Panel>
          )}
          {d.theses_en_depassement.length > 0 && (
            <Panel title={`${b.overrun} (${d.theses_en_depassement.length})`}>
              <p className="mb-2 text-xs text-muted-foreground">{b.overrunHelp}</p>
              <ul>
                {d.theses_en_depassement.map((x) => (
                  <li key={x.id} className={`${row} grid grid-cols-[6rem_1fr] gap-x-3`}>
                    <span className="cote">{t.espace.supervisions.year(Number(x.statut))}</span>
                    <span className="min-w-0">
                      <Link href="/espace/encadrements" className="font-bold hover:underline">{x.titre}</Link>
                      <span className="block text-xs text-muted-foreground">{x.detail}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
          {admin && (
            <>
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
            </>
          )}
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
                      <span className="field-label mr-2">{b.actions[a.statut] ?? a.statut}</span>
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
