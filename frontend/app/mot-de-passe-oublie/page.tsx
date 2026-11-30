"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/espace/fields";
import { send } from "@/lib/api/send";
import { t } from "@/messages/fr";

export default function ForgotPage() {
  const [sent, setSent] = useState(false);
  const p = t.public.password;
  return (
    <div className="mx-auto max-w-sm py-10">
      <h1 className="text-3xl font-semibold">{p.forgotTitle}</h1>
      {sent ? (
        <p role="status" className="mt-6">{p.sent}</p>
      ) : (
        <form
          className="mt-6 flex flex-col gap-4"
          onSubmit={async (e) => {
            e.preventDefault();
            await send("/api/auth/password-reset/", "POST", { email: new FormData(e.currentTarget).get("email") });
            setSent(true);
          }}
        >
          <p className="text-sm text-muted-foreground">{p.forgotHelp}</p>
          <TextField name="email" type="email" label={t.public.login.email} required />
          <Button type="submit" size="lg">{p.send}</Button>
        </form>
      )}
    </div>
  );
}
