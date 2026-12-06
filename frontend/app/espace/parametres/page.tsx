"use client";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { CheckboxField, TextAreaField, TextField, formValues } from "@/components/espace/fields";
import { EspaceTitle } from "@/components/espace/page-title";
import { get, send, type FieldErrors } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type S = Schemas["SiteSettingsAdmin"];

export default function ParametresPage() {
  const [s, setS] = useState<S | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});
  useEffect(() => { get<S>("/api/gestion/parametres/").then(setS); }, []);
  const p = t.espace.settings;
  if (!s) return null;
  return (
    <form
      className="flex flex-col gap-8"
      onSubmit={async (e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        const logo = fd.get("logo") as File | null;
        const body = formValues(fd, { bools: ["qa_active"] });
        let payload: Record<string, unknown> | FormData = body;
        if (logo?.size) {
          payload = new FormData();
          for (const [k, v] of Object.entries(body)) payload.append(k, String(v ?? ""));
          payload.append("logo", logo);
        }
        const r = await send<S>("/api/gestion/parametres/", "PATCH", payload);
        if (r.ok) { setS(r.data); setErrors({}); toast.success(t.espace.toast.saved); }
        else { setErrors(r.errors); toast.error(t.espace.toast.error); }
      }}
    >
      <EspaceTitle title={p.title}><Button type="submit">{t.espace.actions.save}</Button></EspaceTitle>
      <section className="grid gap-4 md:grid-cols-2">
        <h2 className="text-lg font-semibold md:col-span-2">{p.identity}</h2>
        <TextField name="nom_labo" label={p.nom} required defaultValue={s.nom_labo} errors={errors} />
        <TextField name="nom_complet" label={p.nomComplet} defaultValue={s.nom_complet} errors={errors} />
        <TextField name="logo" type="file" label={p.logo} errors={errors} />
        <TextField name="couleur_primaire" label={p.couleur} help={p.couleurHelp} defaultValue={s.couleur_primaire} placeholder={p.couleurPlaceholder} errors={errors} />
      </section>
      <section className="grid gap-4 md:grid-cols-2">
        <h2 className="text-lg font-semibold md:col-span-2">{p.seo}</h2>
        <TextField name="seo_titre" label={p.seoTitre} defaultValue={s.seo_titre} errors={errors} />
        <TextField name="seo_mots_cles" label={p.seoMots} defaultValue={s.seo_mots_cles} errors={errors} />
        <TextAreaField name="seo_description" label={p.seoDescription} defaultValue={s.seo_description} errors={errors} className="md:col-span-2" />
      </section>
      <section className="grid gap-4 md:grid-cols-2">
        <h2 className="text-lg font-semibold md:col-span-2">{p.contact}</h2>
        <TextAreaField name="adresse" label={p.adresse} defaultValue={s.adresse} errors={errors} className="md:col-span-2" />
        <TextField name="telephone" label={p.telephone} defaultValue={s.telephone} errors={errors} />
        <TextField name="email_contact" type="email" label={p.email} defaultValue={s.email_contact} errors={errors} />
        <TextField name="site_web" type="url" label={p.site} defaultValue={s.site_web} errors={errors} />
        <TextField name="facebook_url" type="url" label="Facebook" defaultValue={s.facebook_url} errors={errors} />
        <TextField name="linkedin_url" type="url" label="LinkedIn" defaultValue={s.linkedin_url} errors={errors} />
        <p className="text-sm text-muted-foreground md:col-span-2">{p.smtp} : <code>{s.smtp_host}</code></p>
      </section>
      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold">{p.features}</h2>
        <CheckboxField name="qa_active" label={p.qa} help={p.qaHelp} defaultChecked={s.qa_active} />
      </section>
    </form>
  );
}
