"use client";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Download } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { TextAreaField, TextField, formValues } from "@/components/espace/fields";
import { EspaceTitle } from "@/components/espace/page-title";
import { TwoFactor } from "@/components/espace/two-factor";
import { send, type FieldErrors } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Self = Schemas["MembreSelf"];

export default function ProfilPage() {
  const [me, setMe] = useState<Self | null | undefined>(undefined);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const p = t.espace.profile;
  const m = t.espace.members;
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
    if (r.ok) { setMe(r.data); setErrors({}); toast.success(t.espace.toast.saved); }
    else { setErrors(r.errors); toast.error(t.espace.toast.error); }
  }

  if (me === undefined) return null;
  if (me === null) {
    return (
      <div className="flex flex-col gap-10">
        <div><EspaceTitle title={p.title} /><p className="text-muted-foreground">{p.noMember}</p></div>
        <TwoFactor />
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-10">
      <form onSubmit={onSubmit} className="flex flex-col gap-6">
        <EspaceTitle title={`${me.prenom} ${me.nom}`}>
          <a href={`/api/report/me/activity/?year=${new Date().getFullYear()}`} className={buttonVariants({ variant: "outline" })}>
            <Download /> {p.activity(new Date().getFullYear())}
          </a>
          <Button type="submit" disabled={pending}>{pending ? t.espace.actions.saving : t.espace.actions.save}</Button>
        </EspaceTitle>
        <p className="text-sm text-muted-foreground">{p.help}</p>
        <div className="grid gap-4 md:grid-cols-2">
          <TextField name="specialite" label={m.specialite} defaultValue={me.specialite} errors={errors} />
          <TextField name="photo" type="file" label={m.photo} help={m.photoHelp} errors={errors} />
          <TextField name="email" type="email" label={m.email} defaultValue={me.email} errors={errors} />
          <TextField name="telephone" label={m.telephone} defaultValue={me.telephone} errors={errors} />
          <TextField name="bureau" label={m.bureau} defaultValue={me.bureau} errors={errors} />
          <TextField name="orcid" label="ORCID" defaultValue={me.orcid} errors={errors} />
          <TextField name="google_scholar_url" type="url" label="Google Scholar" defaultValue={me.google_scholar_url} errors={errors} />
          <TextField name="researchgate_url" type="url" label="ResearchGate" defaultValue={me.researchgate_url} errors={errors} />
          <TextField name="linkedin_url" type="url" label="LinkedIn" defaultValue={me.linkedin_url} errors={errors} />
          <TextAreaField name="biographie" label={m.biographie} rows={6} defaultValue={me.biographie} errors={errors} className="md:col-span-2" />
        </div>
      </form>
      <TwoFactor />
    </div>
  );
}
