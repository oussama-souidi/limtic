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
          <Button type="submit">{r.newCampaign}</Button>
        </form>
      )}
      {data && data.length === 0 && <p className="text-muted-foreground">{r.noCampaign}</p>}
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((c) => (
          <li key={c.id}>
            <Link href={`/espace/rapports/${c.annee}`} className="flex flex-col gap-1 rounded-lg border bg-card p-4 outline-none hover:border-primary/50 focus-visible:ring-3 focus-visible:ring-ring/50">
              <span className="font-heading text-2xl font-semibold">{c.annee}</span>
              <span className="text-sm text-muted-foreground">{r.statut[c.statut ?? "PREPARATION"]}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
