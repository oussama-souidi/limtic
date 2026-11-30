"use client";
import { useState } from "react";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { useArray } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
import { get, send } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Rapport = Schemas["Rapport"];
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
const size = (n: number) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} Mo` : `${Math.ceil(n / 1e3)} Ko`);

export function VersionsTab({ annee, closed }: { annee: number; closed: boolean }) {
  const me = useMe();
  const superAdmin = me.role === "SUPER_ADMIN";
  const { data, reload } = useArray<Rapport>(`/api/report/${annee}/versions/`);
  const history = useArray<{ le: string; utilisateur: string; version: number; nature: string; format: string }>(superAdmin ? `/api/report/${annee}/telechargements/` : `/api/report/${annee}/versions/`);
  const [busy, setBusy] = useState(false);
  const v = t.reports.versions;

  async function generate(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    setBusy(true);
    const r = await send("/api/report/" + annee + "/generate/", "POST", {
      final: fd.get("final") === "on", avec_cin: fd.get("avec_cin") === "on", inclure_soumis: fd.get("soumis") === "on",
    });
    setBusy(false);
    if (r.ok) { toast.success(v.generated); reload(); history.reload(); }
    else toast.error(r.errors.detail ?? t.espace.toast.error);
  }

  async function download(id: number, format: string) {
    try {
      const { url } = await get<{ url: string }>(`/api/report/files/${id}/download/`, { format });
      window.location.assign(url);
      history.reload();
    } catch {
      toast.error(t.common.states.error);
    }
  }

  return (
    <div className="flex flex-col gap-8">
      {superAdmin && (
        <form onSubmit={generate} className="flex flex-col gap-3 rounded-lg border p-4">
          <h2 className="text-lg font-semibold">{v.generate}</h2>
          <label className="flex items-start gap-2 text-sm"><input type="checkbox" name="final" disabled={!closed} className="mt-0.5 size-4 accent-primary" /><span>{v.final}<span className="block text-xs text-muted-foreground">{v.finalHelp}</span></span></label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="avec_cin" className="size-4 accent-primary" />{v.withCin}</label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="soumis" className="size-4 accent-primary" />{v.withSubmitted}</label>
          <Button type="submit" disabled={busy} className="self-start">{busy ? v.generating : v.generate}</Button>
        </form>
      )}
      <section>
        {data?.length === 0 && <p className="text-muted-foreground">{v.none}</p>}
        <ul className="flex flex-col gap-3">
          {data?.map((r) => (
            <li key={r.id} className="rounded-lg border p-4">
              <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                <span className="font-semibold">v{r.version}</span>
                <span className={r.nature === "FINALE" ? "text-success" : "text-warning"}>{r.nature === "FINALE" ? v.final : "Provisoire"}</span>
                {r.avec_cin && <span className="text-xs text-destructive">{v.cin}</span>}
                {r.remplace && <span className="text-xs text-muted-foreground">({v.replaced})</span>}
                <span className="text-sm text-muted-foreground">{dt.format(new Date(r.genere_le))} · {r.genere_par_email}</span>
              </div>
              <ul className="mt-2 flex flex-col gap-1">
                {r.formats.map((f) => (
                  <li key={f.format} className="flex flex-wrap items-center gap-2 text-sm">
                    <Button variant="outline" size="sm" onClick={() => download(r.id, f.format)}><Download /> {f.format.toUpperCase()}</Button>
                    <span className="text-muted-foreground">{f.nom} · {size(f.size)}</span>
                    <code className="hidden truncate text-xs text-muted-foreground md:inline" title={v.sha}>{v.sha} {f.sha256}</code>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      </section>
      {superAdmin && history.data && (
        <section>
          <h2 className="mb-2 text-lg font-semibold">{v.history}</h2>
          <ul className="text-sm text-muted-foreground">
            {history.data.map((h, i) => <li key={i}>{dt.format(new Date(h.le))} — {h.utilisateur} — v{h.version} ({h.nature}) — {h.format}</li>)}
          </ul>
        </section>
      )}
    </div>
  );
}
