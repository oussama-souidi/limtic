"use client";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Download } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { TextAreaField, FileField, TextField, formValues } from "@/components/espace/fields";
import { EspaceTitle } from "@/components/espace/page-title";
import { PasswordChange } from "@/components/espace/password-change";
import { TwoFactor } from "@/components/espace/two-factor";
import { send, type FieldErrors } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { mediaUrl } from "@/lib/media";
import { categoryLabel, grades } from "@/lib/labels";
import { useArray } from "@/components/espace/use-list";
import { t } from "@/messages/fr";

type Self = Schemas["MembreSelf"];

export default function ProfilPage() {
  const [me, setMe] = useState<Self | null | undefined>(undefined);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const p = t.espace.profile;
  const m = t.espace.members;
  const [dirty, setDirty] = useState(false);
  const campagnes = useArray<Schemas["Campagne"]>("/api/report/campagnes/").data;
  // The activity record follows the campaign people are filling, not the calendar year.
  const year = campagnes?.find((c) => c.statut === "SAISIE_OUVERTE" || c.statut === "REVUE")?.annee ?? new Date().getFullYear();
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);
  useEffect(() => {
    fetch("/api/gestion/moi/membre/", { credentials: "same-origin" }).then((r) => (r.ok ? r.json() : null)).then(setMe);
  }, []);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setPending(true);
    const fd = new FormData(e.currentTarget);
    const photo = fd.get("photo") as File | null;
    const body = formValues(fd, {});
    let payload: Record<string, unknown> | FormData = body;
    if (photo?.size) {
      payload = new FormData();
      for (const [k, v] of Object.entries(body)) payload.append(k, String(v ?? ""));
      payload.append("photo", photo);
    }
    const r = await send<Self>("/api/gestion/moi/membre/", "PATCH", payload);
    setPending(false);
    if (r.ok) { setMe(r.data); setErrors({}); setDirty(false); toast.success(t.espace.toast.saved); }
    else { setErrors(r.errors); toast.error(t.espace.toast.error); }
  }

  if (me === undefined) return null;
  if (me === null) {
    return (
      <div className="flex flex-col gap-10">
        <div><EspaceTitle title={p.title} /><p className="max-w-measure text-muted-foreground">{p.noMember}</p></div>
        <PasswordChange />
        <TwoFactor />
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-10">
      <form onSubmit={onSubmit} onChange={() => setDirty(true)} className="flex flex-col gap-6" noValidate>
        <EspaceTitle title={`${me.prenom} ${me.nom}`}>
          <a href={`/api/report/me/activity/?year=${year}`} className={buttonVariants({ variant: "outline" })}>
            <Download /> {p.activity(year)}
          </a>
        </EspaceTitle>
        <dl className="flex flex-wrap gap-x-8 gap-y-1 text-sm">
          <div><dt className="field-label inline text-muted-foreground">{m.categorie}</dt> <dd className="inline">{categoryLabel[me.categorie] ?? me.categorie}</dd></div>
          {me.grade && <div><dt className="field-label inline text-muted-foreground">{m.grade}</dt> <dd className="inline">{Object.fromEntries(grades)[me.grade] ?? me.grade}</dd></div>}
          <p className="basis-full text-xs text-muted-foreground">{p.situationHelp}</p>
        </dl>
        <p className="text-sm text-muted-foreground">{p.help}</p>
        <div className="grid gap-4 md:grid-cols-2">
          <TextField name="specialite" label={m.specialite} defaultValue={me.specialite} errors={errors} />
          <FileField name="photo" accept="image/jpeg,image/png" preview={me.photo ? mediaUrl(me.photo) : null} label={m.photo} help={m.photoHelp} errors={errors} />
          <TextField name="email" type="email" label={m.email} defaultValue={me.email} errors={errors} />
          <TextField name="telephone" label={m.telephone} defaultValue={me.telephone} errors={errors} />
          <TextField name="bureau" label={m.bureau} defaultValue={me.bureau} errors={errors} />
          <TextField name="orcid" label="ORCID" defaultValue={me.orcid} errors={errors} />
          <TextField name="google_scholar_url" type="url" label="Google Scholar" defaultValue={me.google_scholar_url} errors={errors} />
          <TextField name="researchgate_url" type="url" label="ResearchGate" defaultValue={me.researchgate_url} errors={errors} />
          <TextField name="linkedin_url" type="url" label="LinkedIn" defaultValue={me.linkedin_url} errors={errors} />
          <TextAreaField name="biographie" label={m.biographie} rows={6} defaultValue={me.biographie} errors={errors} className="md:col-span-2" />
        </div>
        {/* Sticky save: the security blocks below make it easy to scroll away from the form. */}
        <div className="sticky bottom-0 z-10 -mx-1 flex items-center justify-end gap-3 border-t border-foreground bg-background px-1 py-3">
          {dirty && <span className="text-sm text-warning">{p.unsaved}</span>}
          <Button type="submit" disabled={pending}>{pending ? t.espace.actions.saving : t.espace.actions.save}</Button>
        </div>
      </form>
      <PasswordChange />
      <TwoFactor />
    </div>
  );
}
