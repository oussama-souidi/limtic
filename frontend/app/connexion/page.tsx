"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { browserApi } from "@/lib/api/browser";
import { hardNavigate } from "@/lib/auth";
import { t } from "@/messages/fr";

function LoginForm() {
  const next = useSearchParams().get("next") ?? "/espace";
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [needsCode, setNeedsCode] = useState(false);
  const l = t.public.login;

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setPending(true);
    setError(null);
    const form = new FormData(e.currentTarget);
    const code = String(form.get("code") ?? "");
    const { error: err } = await browserApi.POST("/api/auth/login/", {
      body: { email: String(form.get("email")), password: String(form.get("password")), ...(code ? { code } : {}) },
    });
    setPending(false);
    if (err) {
      // Right password on an account with two-step login: ask for the code.
      const body = err as { otp_requis?: boolean; code?: string };
      if (body.otp_requis) {
        setNeedsCode(true);
        return setError(body.code ? l.codeInvalid : null);
      }
      return setError(l.invalid);
    }
    // Only allow internal redirects.
    hardNavigate(next.startsWith("/") && !next.startsWith("//") ? next : "/espace");
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="email">{l.email}</Label>
        <Input id="email" name="email" type="email" autoComplete="email" required className="h-9" />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="password">{l.password}</Label>
        <Input id="password" name="password" type="password" autoComplete="current-password" required className="h-9" />
      </div>
      {needsCode && (
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="code">{l.code}</Label>
          <Input id="code" name="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} required autoFocus className="h-9 font-mono tracking-[0.3em]" aria-describedby="code-help" />
          <p id="code-help" className="text-xs text-muted-foreground">{l.codeHelp}</p>
        </div>
      )}
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <Button type="submit" size="lg" disabled={pending}>
        {pending ? t.common.states.loading : l.submit}
      </Button>
      <Link href="/mot-de-passe-oublie" className="text-center text-sm text-brand-ink hover:underline">
        {l.forgot}
      </Link>
    </form>
  );
}

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-sm py-10">
      <h1 className="text-3xl font-semibold">{t.public.login.title}</h1>
      <p className="mt-2 mb-6 text-muted-foreground">{t.public.login.subtitle}</p>
      <Suspense>
        <LoginForm />
      </Suspense>
    </div>
  );
}
