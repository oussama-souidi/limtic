"use client";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { DataTable } from "@/components/espace/data-table";
import { EspaceTitle } from "@/components/espace/page-title";
import { FicheTab, type FieldSpec } from "@/components/espace/rapport/fiche-tab";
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
const f = t.reports.fields;

const KINDS: { key: string; endpoint: string; columns: [string, string][]; fields: FieldSpec[] }[] = [
  { key: "brevets", endpoint: "/api/report/fiches/brevets/", columns: [["reference", f.reference], ["intitule", f.intitule], ["annee", f.annee]], fields: [
    { name: "type", label: f.type, kind: "select", required: true, options: [["INNORPI", "INNORPI"], ["PCT", "PCT"], ["AUTRE", "Autre"]] },
    { name: "reference", label: f.reference, kind: "text", required: true },
    { name: "intitule", label: f.intitule, kind: "text", required: true },
    { name: "inventeurs", label: f.inventeurs, kind: "members" },
    { name: "inventeurs_externes", label: f.inventeursExternes, kind: "text" },
    { name: "etat", label: f.etat, kind: "select", options: [["DEPOSE", "Déposé"], ["DELIVRE", "Délivré"]] },
  ] },
  { key: "obtentions", endpoint: "/api/report/fiches/obtentions/", columns: [["titre", f.titre], ["reference", f.reference], ["annee", f.annee]], fields: [
    { name: "titre", label: f.titre, kind: "text", required: true },
    { name: "reference", label: f.reference, kind: "text", required: true },
    { name: "obtenteurs", label: f.obtenteurs, kind: "text" },
  ] },
  { key: "habilitations", endpoint: "/api/report/fiches/habilitations/", columns: [["titre", f.titre], ["annee", f.annee]], fields: [
    { name: "titre", label: f.titre, kind: "text", required: true },
    { name: "titulaire", label: f.titulaire, kind: "member", required: true },
    { name: "encadreur", label: f.encadreur, kind: "member", required: true },
    { name: "nature", label: f.nature, kind: "select", required: true, options: [["HABILITATION", "Habilitation universitaire"], ["AGREGATION_HU", "Agrégation HU"]] },
  ] },
  { key: "conventions", endpoint: "/api/report/fiches/conventions/", columns: [["reference", f.reference], ["partenaire", f.partenaire], ["annee", f.annee]], fields: [
    { name: "reference", label: f.reference, kind: "text", required: true },
    { name: "type", label: f.type, kind: "select", required: true, options: [["SOCIO_ECONOMIQUE", "Milieu socio-économique"], ["COOP_INTERNATIONALE", "Coopération internationale"], ["AUTRE", "Autre"]] },
    { name: "partenaire", label: f.partenaire, kind: "text" },
    { name: "pays", label: f.pays, kind: "text" },
    { name: "secteur", label: f.secteur, kind: "text" },
    { name: "objet", label: f.objet, kind: "textarea" },
    { name: "date_debut", label: f.dateDebut, kind: "date" },
    { name: "date_fin", label: f.dateFin, kind: "date" },
    { name: "responsable", label: f.responsable, kind: "member" },
  ] },
  { key: "projets", endpoint: "/api/report/fiches/projets/", columns: [["intitule", f.intitule], ["type", f.type], ["annee", f.annee]], fields: [
    { name: "intitule", label: f.intitule, kind: "text", required: true },
    { name: "type", label: f.type, kind: "select", required: true, options: [["NATIONAL", "National"], ["INTERNATIONAL", "International"], ["CONTRAT", "Contrat"]] },
    { name: "coordinateur", label: f.coordinateur, kind: "member" },
    { name: "coordinateur_externe", label: f.coordinateurExterne, kind: "text" },
    { name: "financeur", label: f.financeur, kind: "text" },
    { name: "date_debut", label: f.dateDebut, kind: "date" },
    { name: "date_fin", label: f.dateFin, kind: "date" },
    { name: "membres", label: f.membres, kind: "members" },
  ] },
];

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
        <span className="self-center rounded bg-muted px-2 py-1 text-sm">{r.statut[c.statut ?? "PREPARATION"]}</span>
        {superAdmin && r.nextStep[c.statut ?? "PREPARATION"].map(([to, label]) => (
          <ConfirmButton key={to} label={label} variant="outline" title={label}
            description={to === "CLOTUREE" ? r.closeWarning : closed ? r.reopenWarning : undefined}
            onConfirm={() => transition(to)} />
        ))}
      </EspaceTitle>
      <Tabs defaultValue="overview">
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
        <TabsContent value="forms" className="pt-4"><FormsTab annee={annee} membres={membres} readOnly={!superAdmin || closed} onSaved={bump} /></TabsContent>
        <TabsContent value="records" className="pt-4">
          <Tabs defaultValue="brevets">
            <TabsList className="flex-wrap">{KINDS.map((k) => <TabsTrigger key={k.key} value={k.key}>{r.kinds[k.key]}</TabsTrigger>)}</TabsList>
            {KINDS.map((k) => (
              <TabsContent key={k.key} value={k.key} className="pt-4">
                <FicheTab endpoint={k.endpoint} annee={annee} fields={k.fields} columns={k.columns} membres={membres} />
              </TabsContent>
            ))}
          </Tabs>
        </TabsContent>
        <TabsContent value="preview" className="pt-4"><PreviewTab annee={annee} /></TabsContent>
        <TabsContent value="versions" className="pt-4"><VersionsTab annee={annee} closed={closed} /></TabsContent>
        <TabsContent value="completeness" className="pt-4"><Completeness annee={annee} /></TabsContent>
        <TabsContent value="rules" className="pt-4"><Rules /></TabsContent>
      </Tabs>
    </div>
  );
}

function Completeness({ annee }: { annee: number }) {
  const [data, setData] = useState<{ chercheurs: { membre: string; slug: string; publications: number; brouillons: number; a_un_compte: boolean }[] } | null>(null);
  useEffect(() => { get<typeof data>(`/api/report/${annee}/completude/`).then(setData); }, [annee]);
  const c = t.reports.completeness;
  return (
    <DataTable
      data={data?.chercheurs.map((x, i) => ({ ...x, id: i })) ?? null}
      columns={[
        { header: c.researcher, cell: (x) => x.membre },
        { header: c.pubs, cell: (x) => x.publications },
        { header: c.drafts, cell: (x) => x.brouillons },
        { header: c.account, cell: (x) => (x.a_un_compte ? t.espace.yes : t.espace.no) },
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
            <input aria-label={`${x.table} ${x.cle}`} defaultValue={x.valeur} className="h-8 w-32 rounded border border-input bg-background px-2"
              onBlur={async (e) => { if (e.target.value !== x.valeur) { const r = await send(`/api/report/correspondances/${x.id}/`, "PATCH", { valeur: e.target.value }); if (r.ok) { toast.success(t.espace.toast.saved); reload(); } } }} />
          ) : x.valeur,
        },
      ]}
    />
  );
}
