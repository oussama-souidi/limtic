"use client";
import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, X } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { GenerateSummary } from "@/components/espace/generate-summary";
import { Textarea } from "@/components/ui/textarea";
import { PageHeader } from "@/components/site/page-header";
import type { DocumentEdit } from "@/components/documents/types";
import { browserApi } from "@/lib/api/browser";
import type { Axe, Schemas } from "@/lib/api/types";
import { useMe } from "@/lib/auth";
import { t } from "@/messages/fr";

const v = t.documents.verify;
const f = v.fields;

type Auteur = { membre: number | null; nom_externe: string; label: string; role: "AUTEUR" | "DIRECTEUR" | "ENCADRANT" };
type Form = {
  titre: string;
  type: string;
  annee: string;
  langue: string;
  doi: string;
  resume_auteur_fr: string;
  resume_auteur_en: string;
  resume_auto: string;
  visibilite: string;
  visibilite_apres_embargo: string;
  date_fin_embargo: string;
  attestation_droits: boolean;
  auteurs: Auteur[];
  mots: string[];
  axes: Record<number, boolean>;
};

function toForm(d: DocumentEdit): Form {
  return {
    titre: d.titre ?? "",
    type: d.type ?? "ARTICLE",
    annee: d.annee ? String(d.annee) : "",
    langue: d.langue ?? "",
    doi: d.doi ?? "",
    resume_auteur_fr: d.resume_auteur_fr ?? "",
    resume_auteur_en: d.resume_auteur_en ?? "",
    resume_auto: d.resume_auto ?? "",
    visibilite: d.visibilite ?? "PRIVE",
    visibilite_apres_embargo: d.visibilite_apres_embargo ?? "",
    date_fin_embargo: d.date_fin_embargo ?? "",
    attestation_droits: d.attestation_droits ?? false,
    auteurs: d.auteurs.map((a) => ({ membre: a.membre?.id ?? null, nom_externe: a.nom_externe ?? "", label: a.nom_affiche, role: a.role ?? "AUTEUR" })),
    mots: d.mots_cles.map((m) => m.libelle),
    axes: Object.fromEntries(d.axes_tous.map((a) => [a.axe.id, a.valide ?? false])),
  };
}

function Confidence({ level }: { level?: unknown }) {
  const key = typeof level === "string" ? level : "rouge";
  const color = key === "vert" ? "bg-success" : key === "orange" ? "bg-warning" : "bg-destructive";
  return (
    <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
      <span className={`size-2.5 ${color}`} aria-hidden />
      {v.confidence[key] ?? key}
    </span>
  );
}

function Field({ label, confidence, children }: { label: string; confidence?: unknown; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="flex items-center justify-between gap-2 font-medium">
        {label}
        {confidence !== undefined && <Confidence level={confidence} />}
      </span>
      {children}
    </label>
  );
}

const selectClass = "h-9 rounded-lg border border-input bg-background px-2.5 text-sm";

export default function VerifyPage() {
  const id = Number(useParams<{ id: string }>().id);
  const me = useMe();
  const isAdmin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const [doc, setDoc] = useState<DocumentEdit | null>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [axes, setAxes] = useState<Axe[]>([]);
  const [pdf, setPdf] = useState<string | null>(null);
  const [newMot, setNewMot] = useState("");
  const [newAuteur, setNewAuteur] = useState("");
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [suggestion, setSuggestion] = useState<Schemas["SuggestionMetadonnees"] | null>(null);

  const load = useCallback(async () => {
    const { data, error } = await browserApi.GET("/api/documents/{id}/edition/", { params: { path: { id } } });
    if (error) setLoadError((error as { detail?: string }).detail ?? t.common.states.error);
    if (data) {
      setDoc(data);
      setForm(toForm(data));
    }
  }, [id]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial fetch
    load();
    browserApi.GET("/api/axes/").then(({ data }) => setAxes(data ?? []));
  }, [load]);

  // The signed link is a download (Content-Disposition: attachment, X-Frame-Options: DENY):
  // fetch it and show it from a blob URL instead.
  useEffect(() => {
    let url: string | null = null;
    (async () => {
      const { data } = await browserApi.GET("/api/documents/{id}/file/", { params: { path: { id } } });
      if (!data?.url) return;
      const res = await fetch(data.url, { credentials: "same-origin" });
      if (!res.ok) return;
      url = URL.createObjectURL(new Blob([await res.arrayBuffer()], { type: "application/pdf" }));
      setPdf(url);
    })();
    return () => {
      if (url) URL.revokeObjectURL(url);
    };
  }, [id]);

  if (loadError) return <p role="alert" className="text-destructive">{loadError}</p>;
  if (!doc || !form) return <p className="text-muted-foreground">{t.common.states.loading}</p>;
  const set = <K extends keyof Form>(key: K, value: Form[K]) => setForm({ ...form, [key]: value });
  const conf = (doc.confiance ?? {}) as Record<string, unknown>;

  async function askModel() {
    setBusy(true);
    const { data } = await browserApi.POST("/api/documents/{id}/suggestion-metadonnees/", { params: { path: { id } } });
    setBusy(false);
    if (!data) { toast.error(t.common.states.error); return; }
    if (!data.disponible) { toast.info(v.suggestUnavailable); return; }
    setSuggestion(data);
  }

  function applySuggestion() {
    if (!suggestion || !form) return;
    setForm({
      ...form,
      titre: suggestion.titre || form.titre,
      annee: suggestion.annee ? String(suggestion.annee) : form.annee,
      doi: suggestion.doi || form.doi,
      auteurs: suggestion.auteurs.length
        ? suggestion.auteurs.map((a) => ({ membre: a.membre, nom_externe: a.membre ? "" : a.nom, label: a.nom, role: "AUTEUR" }))
        : form.auteurs,
    });
    setSuggestion(null);
  }

  async function save(silent = false) {
    if (!form) return false;
    setBusy(true);
    const { data, error } = await browserApi.PATCH("/api/documents/{id}/", {
      params: { path: { id } },
      body: {
        titre: form.titre,
        type: form.type as never,
        annee: form.annee ? Number(form.annee) : null,
        langue: form.langue,
        doi: form.doi,
        resume_auteur_fr: form.resume_auteur_fr,
        resume_auteur_en: form.resume_auteur_en,
        resume_auto: form.resume_auto,
        visibilite: form.visibilite as never,
        visibilite_apres_embargo: form.visibilite_apres_embargo as never,
        date_fin_embargo: form.date_fin_embargo || null,
        attestation_droits: form.attestation_droits,
        auteurs_saisis: form.auteurs.map((a) => ({ membre: a.membre, nom_externe: a.nom_externe, role: a.role })),
        mots_cles_saisis: form.mots,
        axes_saisis: Object.entries(form.axes).map(([axe, valide]) => ({ axe: Number(axe), valide })),
      },
    });
    setBusy(false);
    if (error || !data) {
      toast.error(Object.values(error ?? {}).flat().join(" ") || v.error);
      return false;
    }
    setDoc(data);
    setForm(toForm(data));
    if (!silent) toast.success(v.saved);
    return true;
  }

  async function run(action: "publish" | "reprocess", message: string) {
    if (action === "publish" && !(await save(true))) return;
    setBusy(true);
    const path = action === "publish" ? "/api/documents/{id}/publish/" : "/api/documents/{id}/reprocess/";
    const { data, error } = await browserApi.POST(path, { params: { path: { id } } });
    setBusy(false);
    if (error || !data) return toast.error((error as { detail?: string })?.detail ?? v.error);
    setDoc(data);
    setForm(toForm(data));
    toast.success(message);
  }

  async function withdraw() {
    const { error } = await browserApi.DELETE("/api/documents/{id}/", { params: { path: { id } } });
    if (error) return toast.error(v.error);
    toast.success(v.withdrawn);
    load();
  }

  const visOptions = Object.entries(t.documents.visibility);
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={v.title} description={doc.titre || t.documents.admin.untitled}>
        <Link href="/espace/documents" className="inline-flex items-center gap-1 text-sm text-brand-ink hover:underline">
          <ArrowLeft className="size-4" /> {v.back}
        </Link>
      </PageHeader>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Badge variant="secondary">{doc.statut_label}</Badge>
        {doc.statut === "ECHEC" && (
          <span className="text-destructive">
            {v.errorMessage} : {doc.message_erreur}
          </span>
        )}
        {(doc.statut === "TELEVERSE" || doc.statut === "EN_TRAITEMENT") && <span className="text-muted-foreground">{v.processing}</span>}
      </div>
      {doc.doublons.length > 0 && (
        <div className="border-l-4 border-warning bg-warning/5 p-3 text-sm">
          <p className="font-medium">{v.duplicates}</p>
          <ul>
            {doc.doublons.map((d) => (
              <li key={d.id}>
                <Link href={`/espace/documents/${d.id}/verifier`} className="text-brand-ink hover:underline">
                  {d.titre}
                </Link>{" "}
                ({v.duplicateReason[d.motif] ?? d.motif})
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-2">
        <section aria-label={v.pdf} className="min-h-[60vh] overflow-hidden rounded-lg border xl:sticky xl:top-24 xl:h-[80vh]">
          {pdf ? (
            <iframe src={pdf} title={v.pdf} className="size-full min-h-[60vh]" />
          ) : (
            <p className="p-6 text-sm text-muted-foreground">{v.pdfLoading}</p>
          )}
        </section>

        <form
          className="flex flex-col gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            save();
          }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-semibold">{v.metadata}</h2>
            <Button type="button" variant="outline" size="sm" disabled={busy} onClick={askModel}>
              {busy ? v.suggesting : v.suggest}
            </Button>
          </div>
          {suggestion && (
            <div className="flex flex-col gap-2 bg-wash p-3 text-sm">
              <p className="field-label text-muted-foreground">{v.suggestTitle}</p>
              <p className="text-xs text-muted-foreground">{v.suggestHelp}</p>
              {(() => {
                // Only what would change: values equal to the form's are not worth reviewing.
                const norm = (x: unknown) => String(x ?? "").trim().toLowerCase();
                const names = suggestion.auteurs.map((a) => a.nom).join(", ");
                const diff = {
                  titre: suggestion.titre && norm(suggestion.titre) !== norm(form.titre) ? suggestion.titre : "",
                  auteurs: names && norm(names) !== norm(form.auteurs.map((a) => a.label).join(", ")) ? names : "",
                  annee: suggestion.annee && norm(suggestion.annee) !== norm(form.annee) ? String(suggestion.annee) : "",
                  doi: suggestion.doi && norm(suggestion.doi) !== norm(form.doi) ? suggestion.doi : "",
                };
                const changed = Object.values(diff).some(Boolean);
                if (!suggestion.titre && !suggestion.annee && !suggestion.doi && !suggestion.auteurs.length) return <p>{v.suggestNone}</p>;
                if (!changed) return <p>{v.suggestSame}</p>;
                return (
                  <>
                    <dl className="grid grid-cols-[6rem_1fr] gap-x-3 gap-y-1">
                      {diff.titre && <><dt className="text-muted-foreground">{f.titre}</dt><dd>{diff.titre}</dd></>}
                      {diff.auteurs && <><dt className="text-muted-foreground">{f.auteurs}</dt><dd>{diff.auteurs}</dd></>}
                      {diff.annee && <><dt className="text-muted-foreground">{f.annee}</dt><dd>{diff.annee}</dd></>}
                      {diff.doi && <><dt className="text-muted-foreground">{f.doi}</dt><dd className="break-all">{diff.doi}</dd></>}
                    </dl>
                    <Button type="button" size="sm" className="self-start" onClick={applySuggestion}>{v.suggestApply}</Button>
                  </>
                );
              })()}
            </div>
          )}
          <Field label={f.titre} confidence={conf.titre}>
            <Input value={form.titre} onChange={(e) => set("titre", e.target.value)} />
          </Field>
          <div className="grid gap-4 sm:grid-cols-3">
            <Field label={f.type}>
              <select value={form.type} onChange={(e) => set("type", e.target.value)} className={selectClass}>
                {t.documents.types.map(([val, l]) => (
                  <option key={val} value={val}>
                    {l}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={f.annee} confidence={conf.annee}>
              <Input type="number" value={form.annee} onChange={(e) => set("annee", e.target.value)} />
            </Field>
            <Field label={f.langue}>
              <select value={form.langue} onChange={(e) => set("langue", e.target.value)} className={selectClass}>
                <option value="">—</option>
                {Object.entries(t.documents.languages).map(([val, l]) => (
                  <option key={val} value={val}>
                    {l}
                  </option>
                ))}
              </select>
            </Field>
          </div>
          <Field label={f.doi} confidence={conf.doi}>
            <Input value={form.doi} onChange={(e) => set("doi", e.target.value)} />
          </Field>

          <fieldset className="flex flex-col gap-2 text-sm">
            <legend className="flex w-full items-center justify-between font-medium">
              {f.auteurs} <Confidence level={conf.auteurs} />
            </legend>
            <ul className="flex flex-wrap gap-1.5">
              {form.auteurs.map((a, i) => (
                <li key={`${a.label}-${i}`}>
                  <Badge variant={a.membre ? "default" : "secondary"}>
                    {a.label}
                    <button type="button" aria-label={v.remove(a.label)} onClick={() => set("auteurs", form.auteurs.filter((_, j) => j !== i))}>
                      <X className="size-3" />
                    </button>
                  </Badge>
                </li>
              ))}
            </ul>
            <div className="flex gap-2">
              <Input value={newAuteur} onChange={(e) => setNewAuteur(e.target.value)} aria-label={f.auteurs} />
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  if (!newAuteur.trim()) return;
                  set("auteurs", [...form.auteurs, { membre: null, nom_externe: newAuteur.trim(), label: newAuteur.trim(), role: "AUTEUR" }]);
                  setNewAuteur("");
                }}
              >
                {v.add}
              </Button>
            </div>
          </fieldset>

          <Field label={f.resume_fr} confidence={conf.resume}>
            <Textarea rows={5} lang="fr" value={form.resume_auteur_fr} onChange={(e) => set("resume_auteur_fr", e.target.value)} />
            <GenerateSummary url={`/api/documents/${id}/resume-genere/`} langue="fr" current={() => form.resume_auteur_fr}
              onText={(text) => setForm((f) => f && { ...f, resume_auteur_fr: text })} />
          </Field>
          <Field label={f.resume_en}>
            <Textarea rows={5} lang="en" value={form.resume_auteur_en} onChange={(e) => set("resume_auteur_en", e.target.value)} />
            <GenerateSummary url={`/api/documents/${id}/resume-genere/`} langue="en" current={() => form.resume_auteur_en}
              onText={(text) => setForm((f) => f && { ...f, resume_auteur_en: text })} />
          </Field>

          <fieldset className="flex flex-col gap-2 text-sm">
            <legend className="flex w-full items-center justify-between font-medium">
              {f.mots_cles} <Confidence level={conf.mots_cles} />
            </legend>
            <ul className="flex flex-wrap gap-1.5">
              {form.mots.map((m) => (
                <li key={m}>
                  <Badge variant="secondary">
                    {m}
                    <button type="button" aria-label={v.remove(m)} onClick={() => set("mots", form.mots.filter((x) => x !== m))}>
                      <X className="size-3" />
                    </button>
                  </Badge>
                </li>
              ))}
            </ul>
            <div className="flex gap-2">
              <Input value={newMot} onChange={(e) => setNewMot(e.target.value)} aria-label={v.addKeyword} placeholder={v.addKeyword} />
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  const m = newMot.trim();
                  if (m && !form.mots.includes(m)) set("mots", [...form.mots, m]);
                  setNewMot("");
                }}
              >
                {v.add}
              </Button>
            </div>
          </fieldset>

          <fieldset className="flex flex-col gap-1 text-sm">
            <legend className="font-medium">{f.axes}</legend>
            {axes.map((axe) => {
              const score = doc.axes_tous.find((x) => x.axe.id === axe.id)?.score;
              return (
                <label key={axe.id} className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={form.axes[axe.id] ?? false}
                    onChange={(e) => set("axes", { ...form.axes, [axe.id]: e.target.checked })}
                  />
                  {axe.intitule}
                  {score != null && <span className="text-xs text-muted-foreground">({score.toFixed(2)})</span>}
                </label>
              );
            })}
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-3">
            <Field label={f.visibilite}>
              <select value={form.visibilite} onChange={(e) => set("visibilite", e.target.value)} className={selectClass}>
                {visOptions.map(([val, l]) => (
                  <option key={val} value={val}>
                    {l}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={f.embargo}>
              <Input type="date" value={form.date_fin_embargo} onChange={(e) => set("date_fin_embargo", e.target.value)} />
            </Field>
            <Field label={f.visibilite_apres}>
              <select value={form.visibilite_apres_embargo} onChange={(e) => set("visibilite_apres_embargo", e.target.value)} className={selectClass}>
                <option value="">{v.none}</option>
                {visOptions.map(([val, l]) => (
                  <option key={val} value={val}>
                    {l}
                  </option>
                ))}
              </select>
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.attestation_droits} onChange={(e) => set("attestation_droits", e.target.checked)} />
            {f.attestation}
          </label>
          {doc.attestation_le && (
            <p className="text-xs text-muted-foreground">{f.attestationDate(new Date(doc.attestation_le).toLocaleString("fr-FR"))}</p>
          )}

          <div className="flex flex-wrap gap-2 border-t pt-4">
            <Button type="submit" variant="outline" disabled={busy}>
              {v.save}
            </Button>
            {isAdmin && (
              <Button type="button" disabled={busy} onClick={() => run("publish", v.published)}>
                {v.publish}
              </Button>
            )}
            <Button type="button" variant="outline" disabled={busy} onClick={() => run("reprocess", v.reprocessed)}>
              {v.reprocess}
            </Button>
            {isAdmin && doc.statut === "PUBLIE" && (
              <Button type="button" variant="destructive" disabled={busy} onClick={withdraw}>
                {v.withdraw}
              </Button>
            )}
          </div>

          <details className="text-sm">
            <summary className="cursor-pointer font-medium">{v.jobs}</summary>
            <ul className="mt-2 flex flex-col gap-1">
              {doc.jobs.map((j) => (
                <li key={j.id} className="flex flex-wrap gap-2">
                  <span>{j.etape_label}</span>
                  <Badge variant={j.statut === "ECHEC" ? "destructive" : "outline"}>{j.statut}</Badge>
                  {j.message && <span className="text-muted-foreground">{j.message}</span>}
                </li>
              ))}
            </ul>
          </details>
        </form>
      </div>
    </div>
  );
}
