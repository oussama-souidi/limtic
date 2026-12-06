"use client";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/espace/fields";
import { send, type FieldErrors } from "@/lib/api/send";
import { t } from "@/messages/fr";

/** Change one's own password while signed in (every role). */
export function PasswordChange() {
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const s = t.espace.password;

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const fd = new FormData(form);
    const ancien = String(fd.get("ancien") ?? "");
    const nouveau = String(fd.get("nouveau") ?? "");
    if (nouveau !== fd.get("confirmation")) { setErrors({ confirmation: s.mismatch }); return; }
    setPending(true);
    const r = await send("/api/auth/mot-de-passe/", "POST", { ancien, nouveau });
    setPending(false);
    if (!r.ok) { setErrors(r.errors); return; }
    setErrors({});
    form.reset();
    toast.success(s.done);
  }

  return (
    <section aria-labelledby="password-title" className="flex flex-col gap-3 border-t border-foreground pt-5">
      <h2 id="password-title" className="text-lg font-semibold">{s.title}</h2>
      <form onSubmit={onSubmit} noValidate className="grid max-w-2xl gap-4 md:grid-cols-2">
        {errors.detail && <p role="alert" className="text-sm text-destructive md:col-span-2">{errors.detail}</p>}
        <TextField name="ancien" type="password" autoComplete="current-password" label={s.current} errors={errors} className="md:col-span-2 md:max-w-xs" />
        <TextField name="nouveau" type="password" autoComplete="new-password" label={s.next} help={s.help} errors={errors} />
        <TextField name="confirmation" type="password" autoComplete="new-password" label={s.confirm} errors={errors} />
        <Button type="submit" variant="outline" className="self-start" disabled={pending}>{s.submit}</Button>
      </form>
    </section>
  );
}
