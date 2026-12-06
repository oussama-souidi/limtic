"use client";
import { useEffect, useState } from "react";
import { UrlTabs } from "@/components/site/url-tabs";
import { TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { EspaceTitle } from "@/components/espace/page-title";
import { FicheTab } from "@/components/espace/rapport/fiche-tab";
import { KINDS } from "@/components/espace/rapport/kinds";
import { useArray } from "@/components/espace/use-list";
import { getAll } from "@/lib/api/send";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

/** Researcher entry for the annual report (F10–F12, F17): own drafts, then submit. */
export default function MesFichesPage() {
  const r = t.reports;
  const { data } = useArray<Schemas["Campagne"]>("/api/report/campagnes/");
  const [membres, setMembres] = useState<MembreLite[]>([]);
  useEffect(() => { getAll<MembreLite>("/api/membres/").then(setMembres); }, []);
  const open = (data ?? []).filter((c) => c.statut === "SAISIE_OUVERTE");
  const kinds = KINDS.filter((k) => !k.adminOnly);

  return (
    <div>
      <EspaceTitle title={r.mine.title} />
      <p className="mb-4 max-w-3xl text-sm text-muted-foreground">{r.mine.description}</p>
      {data && open.length === 0 && <p className="text-sm text-muted-foreground">{r.mine.none}</p>}
      {open.map((c) => (
        <section key={c.annee} className="mb-8">
          <h2 className="font-medium">{r.mine.campaign(c.annee)}</h2>
          <p className="mb-3 text-sm text-brand-ink">
            {r.mine.open(c.date_echeance ? new Intl.DateTimeFormat("fr-FR", { dateStyle: "long" }).format(new Date(c.date_echeance)) : null)}
          </p>
          <UrlTabs defaultValue={kinds[0].key} values={kinds.map((k) => k.key)}>
            <TabsList className="flex-wrap">
              {kinds.map((k) => <TabsTrigger key={k.key} value={k.key}>{r.kinds[k.key]}</TabsTrigger>)}
            </TabsList>
            {kinds.map((k) => (
              <TabsContent key={k.key} value={k.key} className="pt-4">
                <FicheTab endpoint={k.endpoint} annee={c.annee} fields={k.fields} columns={k.columns} membres={membres} empty={r.kindsEmpty[k.key]} />
              </TabsContent>
            ))}
          </UrlTabs>
        </section>
      ))}
    </div>
  );
}
