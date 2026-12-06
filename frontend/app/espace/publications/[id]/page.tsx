"use client";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthorsEditor, type AuteurValue } from "@/components/espace/authors-editor";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { CheckboxField, CheckboxList, SelectField, TextAreaField, TextField, formValues, selectClass } from "@/components/espace/fields";
import { GenerateSummary } from "@/components/espace/generate-summary";
import { EspaceTitle } from "@/components/espace/page-title";
import { StatusBadge } from "@/components/espace/status-badge";
import { useArray } from "@/components/espace/use-list";
import { useMe } from "@/lib/auth";
import { get, getAll, send, type FieldErrors } from "@/lib/api/send";
import type { MembreLite, Schemas } from "@/lib/api/types";
import { indexations, publicationTypes } from "@/lib/labels";
import { t } from "@/messages/fr";

type Pub = Schemas["PublicationWrite"];
type DoiDraft = Schemas["DoiDraft"];
type Venue = Schemas["Venue"];
const VENUE_TYPES = new Set(["JOURNAL", "CONF_INT", "CONF_NAT"]);
const RANKS_JOURNAL = [["Q1", "Q1"], ["Q2", "Q2"], ["Q3", "Q3"], ["Q4", "Q4"]] as const;
const RANKS_CORE = [["A*", "A*"], ["A", "A"], ["B", "B"], ["C", "C"]] as const;
const dt = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long" });

export default function PublicationFormPage() {
  const { id } = useParams<{ id: string }>();
  const isNew = id === "nouveau";
  const router = useRouter();
  const me = useMe();
  const admin = me.role === "ADMIN" || me.role === "SUPER_ADMIN";
  const [pub, setPub] = useState<Pub | null>(null);
  const [type, setType] = useState("JOURNAL");
  const [auteurs, setAuteurs] = useState<AuteurValue[]>([]);
  const [membres, setMembres] = useState<MembreLite[]>([]);
  const [venues, setVenues] = useState<Venue[]>([]);
  const [venueId, setVenueId] = useState<string>("");
  const [newVenue, setNewVenue] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const [motif, setMotif] = useState("");
  const [doi, setDoi] = useState("");
  const [draft, setDraft] = useState<Partial<Pub> | null>(null);
  const [doublon, setDoublon] = useState<number | null>(null);
  const [formKey, setFormKey] = useState(0);
  const axes = useArray<Schemas["Axe"]>("/api/axes/").data;
  const p = t.espace.publications;

  useEffect(() => {
    getAll<MembreLite>("/api/membres/").then((list) => {
      setMembres(list);
      // New publication by a researcher: pre-fill them as first author.
      const mine = isNew && list.find((m) => m.slug === me.membre_slug);
      if (mine) setAuteurs([{ membre: mine.id }]);
    });
    getAll<Venue>("/api/gestion/venues/").then(setVenues);
    if (isNew) return;
    get<Pub>(`/api/gestion/publications/${id}/`).then((d) => {
      setPub(d);
      setType(d.type);
      setVenueId(d.venue ? String(d.venue) : "");
      setAuteurs(d.auteurs_detail.map((a) => (a.membre ? { membre: a.membre.id } : { nom_externe: a.nom_externe })));
    });
  }, [id, isNew, me.membre_slug]);

  const editable = isNew || admin || pub?.statut === "BROUILLON";

  async function importDoi() {
    setPending(true);
    const res = await fetch(`/api/gestion/publications/doi/?doi=${encodeURIComponent(doi.trim())}`, { credentials: "same-origin" });
    const body = await res.json().catch(() => ({}));
    setPending(false);
    if (!res.ok) {
      const msg = body.doi ?? body.detail;
      setErrors({ doi_import: Array.isArray(msg) ? msg.join(" ") : msg ?? t.espace.toast.error });
      return;
    }
    const d = body as DoiDraft;
    setErrors({});
    setType(d.type);
    // Crossref gives a name; reuse an existing venue with that name before offering to add one.
    const known = !d.venue && d.venue_nom
      ? venues.find((x) => x.nom.localeCompare(d.venue_nom ?? "", "fr", { sensitivity: "base" }) === 0)
      : undefined;
    const venue = d.venue ?? known?.id;
    setVenueId(venue ? String(venue) : "");
    setNewVenue(!venue && d.venue_nom ? d.venue_nom : "");
    if (d.auteurs.length) {
      setAuteurs(d.auteurs.map((a) => (a.membre ? { membre: a.membre } : { nom_externe: a.nom_externe })));
    }
    const { titre, resume, doi: doiValue, url, volume, numero, pages, editeur, titre_ouvrage, isbn } = d;
    setDraft({
      titre, resume, doi: doiValue, url, volume, numero, pages, editeur, titre_ouvrage, isbn,
      type: d.type as Pub["type"], annee: d.annee ?? undefined, venue: venue ?? undefined,
    });
    setDoublon(d.doublon ?? null);
    setFormKey((k) => k + 1); // remount: the inputs are uncontrolled and read defaultValue once
    toast.success(p.doiImported);
  }

  async function createVenue(nom: string): Promise<number | null> {
    const r = await send<Venue>("/api/gestion/venues/", "POST", {
      nom, type: type === "JOURNAL" ? "JOURNAL" : "CONFERENCE",
    });
    if (!r.ok) { toast.error(r.errors.nom ?? r.errors.detail ?? t.espace.toast.error); return null; }
    setVenues((v) => [...v, r.data]);
    setVenueId(String(r.data.id));
    setNewVenue("");
    return r.data.id;
  }

  const addVenue = () => createVenue(newVenue);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    // Which button sent the form: plain save, save + submit, or save + validate.
    const intent = ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value ?? "save";
    setPending(true);
    const fd = new FormData(e.currentTarget);
    // A venue typed in (e.g. from a DOI import) but not yet in the list is created first.
    if (VENUE_TYPES.has(type) && !fd.get("venue") && newVenue.trim().length >= 3) {
      const created = await createVenue(newVenue.trim());
      if (created) fd.set("venue", String(created));
    }
    const values = formValues(fd, {
      ints: ["annee", "citations", "venue"], bools: ["est_impactee", "featured"], lists: ["axes"], nullable: ["doi"],
    });
    values.auteurs = auteurs;
    values.mots_cles = String(fd.get("mots_cles") ?? "").split(",").map((s) => s.trim()).filter(Boolean);
    if (!VENUE_TYPES.has(type)) values.venue = null;
    if (!admin) { delete values.est_impactee; delete values.featured; }
    const r = await send<Pub>(isNew ? "/api/gestion/publications/" : `/api/gestion/publications/${id}/`, isNew ? "POST" : "PATCH", values);
    setPending(false);
    if (!r.ok) {
      setErrors(r.errors);
      toast.error(r.errors.detail ?? t.espace.toast.error);
      return;
    }
    let saved = r.data;
    if (intent !== "save") {
      const tr = await send<Pub>(`/api/gestion/publications/${r.data.id}/${intent}/`, "POST");
      if (tr.ok) saved = tr.data;
      else toast.error(tr.errors.detail ?? t.espace.toast.error);
    }
    toast.success(t.espace.toast.saved);
    if (isNew) router.replace(`/espace/publications/${saved.id}`);
    else setPub(saved);
  }

  async function transition(action: "soumettre" | "valider" | "rejeter" | "corriger") {
    const r = await send<Pub>(`/api/gestion/publications/${id}/${action}/`, "POST", action === "rejeter" ? { motif } : undefined);
    if (r.ok) { setPub(r.data); toast.success(t.espace.toast.saved); }
    else toast.error(r.errors.detail ?? r.errors.motif ?? t.espace.toast.error);
  }

  async function onDelete() {
    const r = await send(`/api/gestion/publications/${id}/`, "DELETE");
    if (r.ok) router.push("/espace/publications");
    else toast.error(r.errors.detail ?? t.espace.toast.error);
  }

  if (!isNew && !pub) return null;
  const v = pub;
  const d = pub ?? draft; // form defaults: the saved record, or the DOI draft
  const show = (types: string[]) => types.includes(type);

  return (
    <div className="flex flex-col gap-6">
      <EspaceTitle title={isNew ? p.newTitle : editable ? p.editTitle : (v?.titre ?? p.editTitle)} back="/espace/publications">
        {v && <StatusBadge statut={v.statut} />}
      </EspaceTitle>
      {v?.motif_rejet && <p role="status" className="border-l-4 border-destructive bg-destructive/5 p-3 text-sm text-destructive">{p.rejectedBecause(v.motif_rejet)}</p>}
      {v && !editable && (
        <div role="status" className="flex flex-wrap items-center justify-between gap-3 border-l-4 border-rule bg-wash p-3 text-sm">
          <p>
            {v.statut === "VALIDE" ? p.lockedValidated(v.valide_le ? dt.format(new Date(v.valide_le)) : "—")
              : v.statut === "SOUMIS" ? p.lockedSubmitted : p.lockedClosed}
          </p>
          {v.statut === "VALIDE" && (
            <ConfirmButton label={p.requestCorrection} variant="outline" title={p.requestCorrection}
              description={p.requestCorrectionDesc} onConfirm={() => transition("corriger")} />
          )}
        </div>
      )}
      {admin && v?.statut === "SOUMIS" && v.cree_par_email && (
        <p className="text-sm text-muted-foreground">{p.submittedBy(v.cree_par_email, dt.format(new Date(v.modifie_le)))}</p>
      )}
      {admin && v && (v.statut === "SOUMIS" || v.statut === "VALIDE") && (
        <div className="flex flex-wrap items-end gap-2 bg-wash p-3">
          <label className="flex flex-1 flex-col gap-1 text-sm">
            {p.rejectReason}
            <Input value={motif} onChange={(e) => setMotif(e.target.value)} className="h-9" />
          </label>
          <Button variant="destructive" disabled={motif.trim().length < 3} onClick={() => transition("rejeter")}>{t.espace.actions.reject}</Button>
        </div>
      )}

      {isNew && (
        <div className="flex flex-col gap-2 bg-wash p-3">
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex min-w-60 flex-1 flex-col gap-1 text-sm font-medium">
              {p.doiImport}
              <Input value={doi} onChange={(e) => setDoi(e.target.value)} placeholder="10.xxxx/…" className="h-9" aria-invalid={errors.doi_import ? true : undefined} />
            </label>
            <Button type="button" variant="outline" disabled={pending || doi.trim().length < 7} onClick={importDoi}>{p.doiImportButton}</Button>
          </div>
          {errors.doi_import ? (
            <p role="alert" className="text-xs text-destructive">{errors.doi_import}</p>
          ) : (
            <p className="text-xs text-muted-foreground">{p.doiImportHelp}</p>
          )}
          {doublon && (
            <p role="status" className="text-sm text-warning">
              {p.doiDuplicate}{" "}
              <a href={`/espace/publications/${doublon}`} className="underline">{p.doiDuplicateLink}</a>
            </p>
          )}
        </div>
      )}

      <form key={formKey} onSubmit={onSubmit} className="flex flex-col gap-6" noValidate>
        <fieldset disabled={!editable} className="grid gap-4 md:grid-cols-2">
          {errors.detail && <p role="alert" className="text-sm text-destructive md:col-span-2">{errors.detail}</p>}
          <SelectField name="type" label={p.type} required options={publicationTypes} defaultValue={d?.type ?? type} onChange={setType} errors={errors} />
          <TextField name="annee" type="number" label={p.annee} required min={1950} max={2100} defaultValue={d?.annee ?? new Date().getFullYear()} errors={errors} />
          <TextField name="titre" label={p.titre} required defaultValue={d?.titre} errors={errors} className="md:col-span-2" />
          <div className="md:col-span-2">
            <AuthorsEditor value={auteurs} onChange={setAuteurs} membres={membres} error={errors.auteurs ?? errors["auteurs.0"]} />
          </div>
          {show([...VENUE_TYPES]) && (
            <div className="flex flex-col gap-1.5 md:col-span-2">
              <label htmlFor="f-venue" className="text-sm font-medium">{p.venue} <span aria-hidden className="text-destructive">*</span></label>
              <select id="f-venue" name="venue" className={selectClass} value={venueId} onChange={(e) => setVenueId(e.target.value)} aria-invalid={errors.venue ? true : undefined}>
                <option value="">—</option>
                {venues.map((x) => <option key={x.id} value={x.id}>{x.nom}{x.acronyme ? ` (${x.acronyme})` : ""}</option>)}
              </select>
              {errors.venue && <p role="alert" className="text-xs text-destructive">{errors.venue}</p>}
              <div className="flex gap-2">
                <Input aria-label={p.venueNew} placeholder={p.venueNew} value={newVenue} onChange={(e) => setNewVenue(e.target.value)} className="h-9" />
                <Button type="button" variant="outline" disabled={newVenue.trim().length < 3} onClick={addVenue}>{t.espace.actions.new}</Button>
              </div>
              {!venueId && newVenue.trim().length >= 3 && <p className="text-xs text-muted-foreground">{p.venueWillCreate(newVenue.trim())}</p>}
            </div>
          )}
          {show(["JOURNAL"]) && <>
            <TextField name="volume" label={p.volume} defaultValue={d?.volume} errors={errors} />
            <TextField name="numero" label={p.numero} defaultValue={d?.numero} errors={errors} />
          </>}
          {show(["CONF_INT", "CONF_NAT"]) && <TextField name="lieu" label={p.lieu} defaultValue={d?.lieu} errors={errors} />}
          {show(["CHAPITRE"]) && <TextField name="titre_ouvrage" label={p.titreOuvrage} required defaultValue={d?.titre_ouvrage} errors={errors} />}
          {show(["CHAPITRE", "OUVRAGE"]) && <>
            <TextField name="editeur" label={p.editeur} required defaultValue={d?.editeur} errors={errors} />
            <TextField name="isbn" label={p.isbn} defaultValue={d?.isbn} errors={errors} />
          </>}
          {show(["RAPPORT"]) && <>
            <TextField name="numero_rapport" label={p.numeroRapport} defaultValue={d?.numero_rapport} errors={errors} />
            <TextField name="institution" label={p.institution} required defaultValue={d?.institution} errors={errors} />
          </>}
          <TextField name="pages" label={p.pages} defaultValue={d?.pages} errors={errors} />
          <TextField name="doi" label={p.doi} defaultValue={d?.doi} errors={errors} placeholder="10.xxxx/…" />
          <TextField name="url" type="url" label={p.url} defaultValue={d?.url} errors={errors} />
          <TextField name="citations" type="number" min={0} label={p.citations} defaultValue={d?.citations} errors={errors} />
          {show(["JOURNAL"]) && (
            <SelectField name="classement" label={p.rankQuartile} options={RANKS_JOURNAL} emptyLabel={t.espace.none} defaultValue={d?.classement} errors={errors} />
          )}
          {show(["CONF_INT", "CONF_NAT"]) && (
            <SelectField name="classement" label={p.rankCore} options={RANKS_CORE} emptyLabel={t.espace.none} defaultValue={d?.classement} errors={errors} />
          )}
          {show([...VENUE_TYPES]) && (
            <TextField name="source_classement" label={p.sourceClassement} defaultValue={d?.source_classement || (type === "JOURNAL" ? "Scimago" : "CORE")} errors={errors} />
          )}
          <SelectField name="indexation" label={p.indexation} options={indexations} emptyLabel={t.espace.none} defaultValue={d?.indexation} errors={errors} />
          <TextField name="mots_cles" label={p.motsCles} help={p.motsClesHelp} defaultValue={d?.mots_cles_detail?.join(", ")} errors={errors} />
          <TextAreaField name="resume" label={p.resume} rows={6} defaultValue={d?.resume} errors={errors} className="md:col-span-2" />
          {editable && v?.document && (
            <div className="md:col-span-2 -mt-2">
              <GenerateSummary
                url={`/api/gestion/publications/${v.id}/resume-genere/`}
                current={() => (document.getElementById("f-resume") as HTMLTextAreaElement | null)?.value ?? ""}
                // The field is uncontrolled (defaultValue): write the draft into it directly.
                onText={(text) => { const el = document.getElementById("f-resume") as HTMLTextAreaElement | null; if (el) el.value = text; }}
              />
            </div>
          )}
          {axes && <CheckboxList name="axes" label={p.axes} options={axes.map((a) => [a.id, a.intitule] as const)} defaultValue={d?.axes ?? []} errors={errors} />}
          {admin && (
            <div className="flex flex-col gap-3">
              <CheckboxField name="est_impactee" label={p.impactee} defaultChecked={d?.est_impactee} />
              <CheckboxField name="featured" label={p.featured} defaultChecked={d?.featured} />
            </div>
          )}
        </fieldset>
        {editable && (
          <div className="flex flex-col gap-2 border-t border-foreground pt-4">
            {!admin && (isNew || v?.statut === "BROUILLON") && <p className="text-sm text-muted-foreground">{p.submitHelp}</p>}
            <div className="flex flex-wrap items-center justify-end gap-2">
              {v && (
                <span className="mr-auto">
                  <ConfirmButton label={t.espace.actions.delete} title={t.espace.actions.deleteTitle} description={t.espace.actions.deleteDesc} onConfirm={onDelete} />
                </span>
              )}
              <Button type="submit" value="save" variant="outline" disabled={pending}>
                {pending ? t.espace.actions.saving : (isNew || v?.statut === "BROUILLON") ? p.saveDraft : t.espace.actions.save}
              </Button>
              {(isNew || v?.statut === "BROUILLON") && !admin && <Button type="submit" value="soumettre" disabled={pending}>{p.saveSubmit}</Button>}
              {admin && (isNew || v?.statut === "BROUILLON" || v?.statut === "SOUMIS") && <Button type="submit" value="valider" disabled={pending}>{p.saveValidate}</Button>}
            </div>
          </div>
        )}
      </form>
    </div>
  );
}
