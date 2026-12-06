"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/espace/fields";
import { send, type FieldErrors } from "@/lib/api/send";
import { check, passwordSchema } from "@/lib/validate";
import { t } from "@/messages/fr";

function ResetForm() {
  const sp = useSearchParams();
  const [errors, setErrors] = useState<FieldErrors>({});
  const [done, setDone] = useState(false);
  const p = t.public.password;
  if (done) {
    return (
      <p role="status" className="mt-6">
        {p.done} <Link href="/connexion" className="text-brand-ink hover:underline">{t.public.login.title}</Link>
      </p>
    );
  }
  return (
    <form
      className="mt-6 flex flex-col gap-4"
      noValidate
      onSubmit={async (e) => {
        e.preventDefault();
        const fd = new FormData(e.currentTarget);
        const invalid = check(passwordSchema, Object.fromEntries(fd));
        if (invalid) return setErrors(invalid);
        const r = await send("/api/auth/password-reset/confirm/", "POST", {
          uid: sp.get("uid"), token: sp.get("token"), password: fd.get("password"),
        });
        if (r.ok) setDone(true);
        else setErrors(r.errors.detail ? { detail: p.invalid } : r.errors);
      }}
    >
      {errors.detail && <p role="alert" className="text-sm text-destructive">{errors.detail}</p>}
      <TextField name="password" type="password" label={p.newPassword} help={p.help} required errors={errors} />
      <TextField name="password2" type="password" label={p.confirm} required errors={errors} />
      <Button type="submit" size="lg">{t.espace.actions.save}</Button>
    </form>
  );
}

export default function ResetPage() {
  return (
    <div className="mx-auto max-w-sm py-10">
      <h1 className="text-3xl font-semibold">{t.public.password.resetTitle}</h1>
      <Suspense>
        <ResetForm />
      </Suspense>
    </div>
  );
}
