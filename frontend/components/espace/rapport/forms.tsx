"use client";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { SelectField, TextField, formValues } from "@/components/espace/fields";
import { get, send, type FieldErrors } from "@/lib/api/send";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

type Identite = Schemas["Identite"];
type Resume = Schemas["Resume"];
type Ligne = Schemas["LigneBudget"];

function Counter({ value }: { value: string }) {
  return <p className={cn("text-xs", value.length > 500 ? "text-destructive" : "text-muted-foreground")}>{t.reports.resume.chars(value.length)}</p>;
}

export function FormsTab({ annee, membres, readOnly, readOnlyReason, onSaved }: { annee: number; membres: MembreLite[]; readOnly: boolean; readOnlyReason?: string; onSaved: () => void }) {
  const [ident, setIdent] = useState<Identite | null>(null);
  const [resume, setResume] = useState<Resume | null>(null);
  const [budget, setBudget] = useState<Ligne[] | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [drafting, setDrafting] = useState(false);
  const r = t.reports;
  useEffect(() => {
    get<Identite>("/api/report/identite/").then(setIdent);
    get<Resume>(`/api/report/${annee}/resume/`).then(setResume);
    get<Ligne[]>(`/api/report/${annee}/budget/`).then(setBudget);
  }, [annee]);

  async function draftBilan() {
    setDrafting(true);
    const res = await send<Schemas["BilanBrouillon"]>(`/api/report/${annee}/resume/brouillon/`, "POST");
    setDrafting(false);
    if (!res.ok) { toast.error(res.errors.detail ?? t.espace.toast.error); return; }
    setResume((cur) => cur && { ...cur, bilan: res.data.texte });
    toast.info(res.data.source === "modele" ? r.resume.draftDone : r.resume.draftFallback);
  }

  async function save(url: string, method: "PATCH" | "PUT", body: unknown, after: (d: never) => void) {
    const res = await send<never>(url, method, body as Record<string, unknown>);
    if (res.ok) { after(res.data); setErrors({}); toast.success(t.espace.toast.saved); onSaved(); }
    else { setErrors(res.errors); toast.error(res.errors.detail ?? t.espace.toast.error); }
  }

  const total = (k: "credits_disponibles" | "credits_engages" | "reliquat") =>
    (budget ?? []).reduce((s, l) => s + Number(l[k] ?? 0), 0).toFixed(3);

  return (
    <div className="flex flex-col gap-10">
      {readOnly && readOnlyReason && <p role="status" className="border-l-4 border-rule bg-wash p-3 text-sm">{readOnlyReason}</p>}
      {ident && (
        <form className="grid gap-4 md:grid-cols-2" onSubmit={(e) => { e.preventDefault(); save("/api/report/identite/", "PATCH", formValues(new FormData(e.currentTarget), { ints: ["chef"] }), setIdent); }}>
          <h2 className="text-lg font-semibold md:col-span-2">{r.identity.title}</h2>
          <fieldset disabled={readOnly} className="contents">
            <TextField name="universite" label={r.identity.universite} required defaultValue={ident.universite} errors={errors} />
            <TextField name="etablissement" label={r.identity.etablissement} required defaultValue={ident.etablissement} errors={errors} />
            <TextField name="denomination" label={r.identity.denomination} required defaultValue={ident.denomination} errors={errors} className="md:col-span-2" />
            <TextField name="code" label={r.identity.code} help={r.identity.codeHelp} required defaultValue={ident.code} errors={errors} />
            <SelectField name="chef" label={r.identity.chef} required emptyLabel="—" options={membres.filter((m) => m.categorie === "ENSEIGNANT_CHERCHEUR").map((m) => [m.id, `${m.nom.toUpperCase()} ${m.prenom}`] as const)} defaultValue={ident.chef} errors={errors} />
            <TextField name="fonction_administrative" label={r.identity.fonction} defaultValue={ident.fonction_administrative} errors={errors} />
            <TextField name="telephone" label={r.identity.telephone} defaultValue={ident.telephone} placeholder="+216…" errors={errors} />
            <TextField name="fax" label={r.identity.fax} defaultValue={ident.fax} errors={errors} />
            <TextField name="email" type="email" label={r.identity.email} required defaultValue={ident.email} errors={errors} />
            <TextField name="site_web" type="url" label={r.identity.site} required defaultValue={ident.site_web} errors={errors} />
            <div className="md:col-span-2"><Button type="submit">{t.espace.actions.save}</Button></div>
          </fieldset>
        </form>
      )}

      {resume && (
        <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); save(`/api/report/${annee}/resume/`, "PATCH", { historique: resume.historique, thematiques: resume.thematiques, bilan: resume.bilan }, setResume); }}>
          <h2 className="text-lg font-semibold">{r.resume.title}</h2>
          <fieldset disabled={readOnly} className="flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="historique">{r.resume.historique}</Label>
              <Textarea id="historique" rows={4} maxLength={500} value={resume.historique ?? ""} onChange={(e) => setResume({ ...resume, historique: e.target.value })} aria-invalid={errors.historique ? true : undefined} />
              <Counter value={resume.historique ?? ""} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="thematiques">{r.resume.thematiques}</Label>
              <Textarea id="thematiques" rows={4} value={resume.thematiques ?? ""} onChange={(e) => setResume({ ...resume, thematiques: e.target.value })} />
              <Button type="button" variant="link" className="self-start px-0" onClick={() => setResume({ ...resume, thematiques: resume.thematiques_proposees })}>{r.resume.useProposal}</Button>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="bilan">{r.resume.bilan}</Label>
              <Textarea id="bilan" rows={4} maxLength={500} value={resume.bilan ?? ""} onChange={(e) => setResume({ ...resume, bilan: e.target.value })} aria-invalid={errors.bilan ? true : undefined} />
              <Counter value={resume.bilan ?? ""} />
              <p className="bg-wash p-2 text-xs text-muted-foreground">{r.resume.proposal} : {resume.bilan_propose}</p>
              <div className="flex flex-wrap gap-4">
                <Button type="button" variant="link" className="px-0" onClick={() => setResume({ ...resume, bilan: resume.bilan_propose })}>{r.resume.useProposal}</Button>
                <Button type="button" variant="link" className="px-0" disabled={drafting} onClick={draftBilan}>{drafting ? r.resume.drafting : r.resume.draft}</Button>
              </div>
            </div>
            <div><Button type="submit">{t.espace.actions.save}</Button></div>
          </fieldset>
        </form>
      )}

      {budget && (
        <form onSubmit={(e) => { e.preventDefault(); save(`/api/report/${annee}/budget/`, "PUT", budget, setBudget); }}>
          <h2 className="mb-3 text-lg font-semibold">{r.budget.title}</h2>
          <fieldset disabled={readOnly}>
            <div className="overflow-x-auto border-t-2 border-foreground">
              <table className="w-full text-sm">
                <thead className="bg-muted/50 text-left"><tr><th className="p-2">{r.budget.rubrique}</th><th className="p-2">{r.budget.dispo}</th><th className="p-2">{r.budget.engages}</th><th className="p-2 text-right">{r.budget.reliquat}</th></tr></thead>
                <tbody>
                  {budget.map((l, i) => {
                    const over = Number(l.credits_engages) > Number(l.credits_disponibles);
                    const upd = (k: "credits_disponibles" | "credits_engages", v: string) => {
                      const next = [...budget];
                      next[i] = { ...l, [k]: v, reliquat: String(Number(k === "credits_disponibles" ? v : l.credits_disponibles) - Number(k === "credits_engages" ? v : l.credits_engages)) };
                      setBudget(next);
                    };
                    return (
                      <tr key={l.rubrique} className="border-t">
                        <td className="p-2">{l.rubrique_label}</td>
                        <td className="p-2"><Input aria-label={`${r.budget.dispo} ${l.rubrique_label}`} type="number" min={0} step="0.001" value={l.credits_disponibles} onChange={(e) => upd("credits_disponibles", e.target.value)} className="h-8" /></td>
                        <td className="p-2"><Input aria-label={`${r.budget.engages} ${l.rubrique_label}`} type="number" min={0} step="0.001" value={l.credits_engages} onChange={(e) => upd("credits_engages", e.target.value)} className="h-8" aria-invalid={over || undefined} /></td>
                        <td className={cn("p-2 text-right tabular-nums", over && "text-destructive")}>{Number(l.reliquat).toFixed(3)}{over && ` (${r.budget.over})`}</td>
                      </tr>
                    );
                  })}
                  <tr className="border-t font-semibold"><td className="p-2">{r.budget.total}</td><td className="p-2 tabular-nums">{total("credits_disponibles")}</td><td className="p-2 tabular-nums">{total("credits_engages")}</td><td className="p-2 text-right tabular-nums">{total("reliquat")}</td></tr>
                </tbody>
              </table>
            </div>
            <Button type="submit" className="mt-3">{t.espace.actions.save}</Button>
          </fieldset>
        </form>
      )}
    </div>
  );
}
