"use client";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EspaceTitle } from "@/components/espace/page-title";
import { useArray } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
import { send } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Campagne = Schemas["Campagne"];

export default function RapportsPage() {
  const me = useMe();
  const { data, reload } = useArray<Campagne>("/api/report/campagnes/");
  const [annee, setAnnee] = useState(String(new Date().getFullYear()));
  const r = t.reports;
  const active = data?.find((c) => c.statut === "SAISIE_OUVERTE" || c.statut === "REVUE");

  async function create(e: React.FormEvent) {
    e.preventDefault();
    const res = await send("/api/report/campagnes/", "POST", { annee: Number(annee) });
    if (res.ok) { toast.success(t.espace.toast.saved); reload(); }
    else toast.error(res.errors.annee ?? res.errors.detail ?? t.espace.toast.error);
  }

  return (
    <div>
      <EspaceTitle title={r.title} />
      {me.role === "SUPER_ADMIN" && (
        <form onSubmit={create} className="mb-6 flex flex-wrap items-end gap-2">
          <label className="flex flex-col gap-1 text-sm">
            {r.year}
            <Input type="number" min={2000} max={2100} value={annee} onChange={(e) => setAnnee(e.target.value)} className="h-9 w-32" />
          </label>
          <Button type="submit">{r.newCampaign(annee)}</Button>
          <p className="basis-full text-xs text-muted-foreground">{r.newCampaignHelp}</p>
          {active && <p role="status" className="basis-full text-sm text-warning">{r.alreadyActive(active.annee)}</p>}
        </form>
      )}
      {data && data.length === 0 && <p className="text-muted-foreground">{r.noCampaign}</p>}
      <ul className="border-t border-foreground">
        {data?.map((c) => (
          <li key={c.id} className="border-b border-rule">
            <Link href={`/espace/rapports/${c.annee}`} className="group flex items-center gap-6 py-4 focus-visible:bg-wash">
              <span className="cote w-24">RA·{c.annee}</span>
              <span className="font-display flex-1 text-2xl font-medium group-hover:underline">{c.annee}</span>
              <span
                className={`font-display border-2 px-1.5 py-px text-[0.6875rem] leading-4 font-medium tracking-[0.08em] uppercase ${
                  c.statut === "SAISIE_OUVERTE" ? "border-brand-ink text-brand-ink" : c.statut === "CLOTUREE" ? "border-foreground bg-foreground text-background" : "border-dashed border-input text-muted-foreground"
                }`}
              >
                {r.statut[c.statut ?? "PREPARATION"]}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
