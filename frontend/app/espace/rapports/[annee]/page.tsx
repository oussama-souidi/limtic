"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { UrlTabs } from "@/components/site/url-tabs";
import { TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { DataTable } from "@/components/espace/data-table";
import { EspaceTitle } from "@/components/espace/page-title";
import { FicheTab } from "@/components/espace/rapport/fiche-tab";
import { KINDS } from "@/components/espace/rapport/kinds";
import { FormsTab } from "@/components/espace/rapport/forms";
import { OverviewTab } from "@/components/espace/rapport/overview";
import { PreviewTab } from "@/components/espace/rapport/preview";
import { VersionsTab } from "@/components/espace/rapport/versions";
import { useArray } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
import { get, getAll, send } from "@/lib/api/send";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Campagne = Schemas["Campagne"];
export default function CampagnePage() {
  const { annee: a } = useParams<{ annee: string }>();
  const annee = Number(a);
  const me = useMe();
  const superAdmin = me.role === "SUPER_ADMIN";
  const [c, setC] = useState<Campagne | null>(null);
  const [membres, setMembres] = useState<MembreLite[]>([]);
  const [version, setVersion] = useState(0);
  const bump = useCallback(() => setVersion((v) => v + 1), []);
  const r = t.reports;
  useEffect(() => {
    get<Campagne>(`/api/report/campagnes/${annee}/`).then(setC);
    getAll<MembreLite>("/api/membres/").then(setMembres);
  }, [annee]);

  async function transition(statut: string) {
    const res = await send<Campagne & { controles?: unknown }>(`/api/report/campagnes/${annee}/statut/`, "PATCH", { statut });
    if (res.ok) { setC(res.data); toast.success(r.statut[statut]); bump(); }
    else toast.error(res.errors.detail ?? t.espace.toast.error);
  }

  if (!c) return null;
  const closed = c.statut === "CLOTUREE";
  return (
    <div>
      <EspaceTitle title={`${r.title} ${annee}`} back="/espace/rapports">
        <span className="field-label self-center border border-foreground px-2 py-1">{r.statut[c.statut ?? "PREPARATION"]}</span>
        {superAdmin && r.nextStep[c.statut ?? "PREPARATION"].map(([to, label]) => (
          <ConfirmButton key={to} label={label} variant="outline" title={label}
            description={to === "CLOTUREE" ? r.closeWarning : closed ? r.reopenWarning : undefined}
            onConfirm={() => transition(to)} />
        ))}
      </EspaceTitle>
      <ol aria-label={r.title} className="mb-2 grid grid-cols-4 border-b border-rule">
        {r.steps.map((st, i) => {
          const at = r.steps.indexOf((c.statut ?? "PREPARATION") as (typeof r.steps)[number]);
          return (
            <li key={st} aria-current={i === at ? "step" : undefined}
              className={`font-display -mb-px border-b-[3px] px-2 py-2 text-xs ${i === at ? "border-brand font-semibold text-foreground" : i < at ? "border-brand-ink/40 text-muted-foreground" : "border-transparent text-muted-foreground"}`}>
              <span className="cote mr-1.5">{i + 1}</span>{r.statut[st]}
            </li>
          );
        })}
      </ol>
      <p className="mb-6 text-sm text-muted-foreground">
        {r.stepHelp[c.statut ?? "PREPARATION"]}
        {c.date_echeance && <> · {r.deadline(new Intl.DateTimeFormat("fr-FR", { dateStyle: "long" }).format(new Date(c.date_echeance)))}</>}
      </p>
      <UrlTabs defaultValue="overview" values={["overview", "forms", "records", "preview", "versions", "completeness", "rules"]}>
        <TabsList className="flex-wrap">
          <TabsTrigger value="overview">{r.tabs.overview}</TabsTrigger>
          <TabsTrigger value="forms">{r.tabs.forms}</TabsTrigger>
          <TabsTrigger value="records">{r.tabs.records}</TabsTrigger>
          <TabsTrigger value="preview">{r.tabs.preview}</TabsTrigger>
          <TabsTrigger value="versions">{r.tabs.versions}</TabsTrigger>
          <TabsTrigger value="completeness">{r.tabs.completeness}</TabsTrigger>
          <TabsTrigger value="rules">{r.tabs.rules}</TabsTrigger>
        </TabsList>
        <TabsContent value="overview" className="pt-4"><OverviewTab annee={annee} version={version} /></TabsContent>
        <TabsContent value="forms" className="pt-4"><FormsTab annee={annee} membres={membres} readOnly={!superAdmin || closed} readOnlyReason={closed ? r.readOnlyClosed : r.readOnlyAdmin} onSaved={bump} /></TabsContent>
        <TabsContent value="records" className="pt-4">
          <UrlTabs param="fiche" defaultValue="brevets">
            <TabsList className="flex-wrap">{KINDS.map((k) => <TabsTrigger key={k.key} value={k.key}>{r.kinds[k.key]}</TabsTrigger>)}</TabsList>
            {KINDS.map((k) => (
              <TabsContent key={k.key} value={k.key} className="pt-4">
                <FicheTab endpoint={k.endpoint} annee={annee} fields={k.fields} columns={k.columns} membres={membres} />
              </TabsContent>
            ))}
          </UrlTabs>
        </TabsContent>
        <TabsContent value="preview" className="pt-4"><PreviewTab annee={annee} /></TabsContent>
        <TabsContent value="versions" className="pt-4"><VersionsTab annee={annee} closed={closed} /></TabsContent>
        <TabsContent value="completeness" className="pt-4"><Completeness annee={annee} /></TabsContent>
        <TabsContent value="rules" className="pt-4"><Rules /></TabsContent>
      </UrlTabs>
    </div>
  );
}

function Completeness({ annee }: { annee: number }) {
  const [data, setData] = useState<{ chercheurs: { id: number; membre: string; slug: string; publications: number; brouillons: number; a_un_compte: boolean }[] } | null>(null);
  useEffect(() => { get<typeof data>(`/api/report/${annee}/completude/`).then(setData); }, [annee]);
  const c = t.reports.completeness;
  return (
    <DataTable
      data={data?.chercheurs ?? null}
      columns={[
        { header: c.researcher, cell: (x) => x.membre },
        { header: c.pubs, cell: (x) => x.publications },
        { header: c.drafts, cell: (x) => x.brouillons },
        {
          header: c.account,
          cell: (x) => (x.a_un_compte ? t.espace.yes : (
            <Link href={`/espace/comptes?membre=${x.id}`} className="text-brand-ink hover:underline">{t.espace.invite}</Link>
          )),
        },
      ]}
    />
  );
}

function Rules() {
  const me = useMe();
  const { data, reload } = useArray<Schemas["Correspondance"]>("/api/report/correspondances/");
  const c = t.reports.rules;
  return (
    <DataTable
      data={data}
      columns={[
        { header: c.table, cell: (x) => x.table },
        { header: c.key, cell: (x) => x.cle },
        {
          header: c.value,
          cell: (x) => me.role === "SUPER_ADMIN" ? (
            <input aria-label={`${x.table} ${x.cle}`} defaultValue={x.valeur} className="h-8 w-32 border border-input bg-background px-2"
              onBlur={async (e) => { if (e.target.value !== x.valeur) { const r = await send(`/api/report/correspondances/${x.id}/`, "PATCH", { valeur: e.target.value }); if (r.ok) { toast.success(t.espace.toast.saved); reload(); } } }} />
          ) : x.valeur,
        },
      ]}
    />
  );
}
