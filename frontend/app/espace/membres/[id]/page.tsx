"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button, buttonVariants } from "@/components/ui/button";
import { ConfirmButton } from "@/components/espace/confirm-button";
import { CheckboxField, CheckboxList, SelectField, TextAreaField, FileField, TextField, formValues } from "@/components/espace/fields";
import { EspaceTitle } from "@/components/espace/page-title";
import { useArray } from "@/components/espace/use-list";
import { get, send, type FieldErrors } from "@/lib/api/send";
import { check, membreDatesSchema } from "@/lib/validate";
import type { Schemas } from "@/lib/api/types";
import { categories, categoryLabel, grades, memberStatuts } from "@/lib/labels";
import { mediaUrl } from "@/lib/media";
import { t } from "@/messages/fr";

type Membre = Schemas["MembreAdmin"];

export default function MembreFormPage() {
  const { id } = useParams<{ id: string }>();
  const isNew = id === "nouveau";
  const router = useRouter();
  const [membre, setMembre] = useState<Membre | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  // Show only the fields that apply: a grade for staff, the director's word for the director.
  const [cat, setCat] = useState<string | null>(null);
  const [dir, setDir] = useState<boolean | null>(null);
  const axes = useArray<Schemas["AxeAdmin"]>("/api/gestion/axes/").data;
  const etabs = useArray<Schemas["Etablissement"]>("/api/gestion/etablissements/").data;
  const m = t.espace.members;

  useEffect(() => {
    if (!isNew) get<Membre>(`/api/gestion/membres/${id}/`).then(setMembre);
  }, [id, isNew]);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const photo = fd.get("photo") as File | null;
    const values = formValues(fd, { ints: ["etablissement"], bools: ["est_directeur"], lists: ["axes"], nullable: ["date_entree", "date_sortie"] });
    const invalid = check(membreDatesSchema, values);
    if (invalid) return setErrors(invalid);
    setPending(true);
    if (!values.cin) delete values.cin;
    const url = isNew ? "/api/gestion/membres/" : `/api/gestion/membres/${id}/`;
    let r = await send<Membre>(url, isNew ? "POST" : "PATCH", values);
    if (r.ok && photo && photo.size) {
      const pf = new FormData();
      pf.append("photo", photo);
      r = await send<Membre>(`/api/gestion/membres/${r.data.id}/`, "PATCH", pf);
    }
    setPending(false);
    if (!r.ok) {
      setErrors(r.errors);
      toast.error(r.errors.detail ?? t.espace.toast.error);
      return;
    }
    toast.success(t.espace.toast.saved);
    router.push("/espace/membres");
  }

  async function onDelete() {
    const r = await send(`/api/gestion/membres/${id}/`, "DELETE");
    if (r.ok) {
      toast.success(t.espace.toast.deleted);
      router.push("/espace/membres");
    } else toast.error(r.errors.detail ?? t.espace.toast.error);
  }

  if (!isNew && !membre) return null;
  const v = membre;
  return (
    <form
      onSubmit={onSubmit}
      onChange={(e) => {
        const el = e.target as unknown as HTMLInputElement;
        if (el.name === "categorie") setCat(el.value);
        if (el.name === "est_directeur") setDir(el.checked);
      }}
      className="flex flex-col gap-8"
      noValidate
    >
      <EspaceTitle title={isNew ? m.newTitle : `${v?.prenom} ${v?.nom}`} back="/espace/membres">
        {!isNew && v && !v.a_un_compte && (
          <Link href={`/espace/comptes?membre=${v.id}`} className={buttonVariants({ variant: "outline" })}>{t.espace.invite}</Link>
        )}
        {!isNew && <ConfirmButton label={t.espace.actions.delete} title={t.espace.actions.deleteTitle} description={t.espace.actions.deleteDesc} onConfirm={onDelete} />}
        <Button type="submit" disabled={pending}>{pending ? t.espace.actions.saving : t.espace.actions.save}</Button>
      </EspaceTitle>
      {errors.detail && <p role="alert" className="text-sm text-destructive">{errors.detail}</p>}

      <section className="grid gap-4 md:grid-cols-2">
        <h2 className="text-lg font-semibold md:col-span-2">{m.identity}</h2>
        <TextField name="nom" label={m.nom} required defaultValue={v?.nom} errors={errors} />
        <TextField name="prenom" label={m.prenom} required defaultValue={v?.prenom} errors={errors} />
        <TextField name="cin" label={m.cin} help={v?.cin_masque ? m.cinCurrent(v.cin_masque) : m.cinHelp} errors={errors} maxLength={8} />
        <FileField name="photo" accept="image/jpeg,image/png" preview={v?.photo ? mediaUrl(v.photo) : null} label={m.photo} help={m.photoHelp} errors={errors} />
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <h2 className="text-lg font-semibold md:col-span-2">{m.position}</h2>
        <SelectField name="categorie" label={m.categorie} required options={categories.map(([k]) => [k, categoryLabel[k]] as const)} defaultValue={v?.categorie} errors={errors} />
        {["ENSEIGNANT_CHERCHEUR", "CADRE_ASSIMILE"].includes(cat ?? v?.categorie ?? "ENSEIGNANT_CHERCHEUR") && (
          <SelectField name="grade" label={m.grade} options={grades} emptyLabel={t.espace.none} defaultValue={v?.grade} errors={errors} />
        )}
        <TextField name="specialite" label={m.specialite} defaultValue={v?.specialite} errors={errors} />
        <SelectField name="statut" label={m.statut} options={memberStatuts} defaultValue={v?.statut ?? "ACTIF"} errors={errors} />
        <SelectField name="etablissement" label={m.etablissement} emptyLabel={t.espace.none} options={(etabs ?? []).map((e) => [e.id, e.nom] as const)} defaultValue={v?.etablissement} errors={errors} />
        <div />
        <TextField name="date_entree" type="date" label={m.dateEntree} defaultValue={v?.date_entree} errors={errors} />
        <TextField name="date_sortie" type="date" label={m.dateSortie} defaultValue={v?.date_sortie} errors={errors} />
        <CheckboxField name="est_directeur" label={m.directeur} defaultChecked={v?.est_directeur} />
        {axes && <CheckboxList name="axes" label={m.axes} options={axes.map((a) => [a.id, a.intitule] as const)} defaultValue={v?.axes ?? []} errors={errors} />}
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <h2 className="text-lg font-semibold md:col-span-2">{m.contact}</h2>
        <TextField name="email" type="email" label={m.email} defaultValue={v?.email} errors={errors} />
        <TextField name="telephone" label={m.telephone} defaultValue={v?.telephone} errors={errors} />
        <TextField name="bureau" label={m.bureau} defaultValue={v?.bureau} errors={errors} />
        <TextField name="orcid" label="ORCID" defaultValue={v?.orcid} errors={errors} />
        <TextField name="google_scholar_url" type="url" label="Google Scholar" defaultValue={v?.google_scholar_url} errors={errors} />
        <TextField name="researchgate_url" type="url" label="ResearchGate" defaultValue={v?.researchgate_url} errors={errors} />
        <TextField name="linkedin_url" type="url" label="LinkedIn" defaultValue={v?.linkedin_url} errors={errors} />
        <TextAreaField name="biographie" label={m.biographie} defaultValue={v?.biographie} errors={errors} className="md:col-span-2" />
        {(dir ?? v?.est_directeur) && (
          <TextAreaField name="mot_du_directeur" label={m.motDirecteur} help={m.motDirecteurHelp} rows={8} defaultValue={v?.mot_du_directeur} errors={errors} className="md:col-span-2" />
        )}
      </section>
    </form>
  );
}
