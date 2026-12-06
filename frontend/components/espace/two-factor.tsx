"use client";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useMe } from "@/lib/auth";
import { send } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

/** Opt-in two-step login (TOTP): set up with an authenticator app, confirm with one code. */
export function TwoFactor() {
  const me = useMe();
  const [active, setActive] = useState(Boolean(me.totp_active));
  const [setup, setSetup] = useState<Schemas["TotpSetup"] | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const s = t.espace.twoFactor;

  async function start() {
    setPending(true);
    const r = await send<Schemas["TotpSetup"]>("/api/auth/2fa/configurer/", "POST");
    setPending(false);
    if (r.ok) { setSetup(r.data); setError(null); } else toast.error(r.errors.detail ?? t.espace.toast.error);
  }

  async function confirm(action: "activer" | "desactiver") {
    setPending(true);
    const r = await send<Schemas["Me"]>(`/api/auth/2fa/${action}/`, "POST", { code });
    setPending(false);
    if (!r.ok) { setError(r.errors.code ?? r.errors.detail ?? t.espace.toast.error); return; }
    setActive(Boolean(r.data.totp_active));
    setSetup(null);
    setCode("");
    setError(null);
    toast.success(r.data.totp_active ? s.enabled : s.disabled);
  }

  const codeField = (action: "activer" | "desactiver", label: string) => (
    <div className="flex flex-wrap items-end gap-2">
      <label className="flex flex-col gap-1 text-sm font-medium">
        {s.code}
        <Input value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" maxLength={6} className="h-9 w-36 font-mono tracking-[0.3em]" aria-invalid={error ? true : undefined} />
      </label>
      <Button type="button" variant={action === "activer" ? "default" : "outline"} disabled={pending || code.length !== 6} onClick={() => confirm(action)}>{label}</Button>
      {error && <p role="alert" className="basis-full text-xs text-destructive">{error}</p>}
    </div>
  );

  return (
    <section aria-labelledby="twofa-title" className="flex flex-col gap-3 border-t border-foreground pt-5">
      <h2 id="twofa-title" className="text-lg font-semibold">{s.title}</h2>
      <p className="max-w-[65ch] text-sm text-muted-foreground">{active ? s.onHelp : s.offHelp}</p>
      {active ? (
        codeField("desactiver", s.disable)
      ) : setup ? (
        <div className="flex flex-col gap-3 bg-wash p-4 text-sm">
          <p>{s.step1}</p>
          <p className="font-mono text-base break-all select-all">{setup.secret.match(/.{1,4}/g)?.join(" ")}</p>
          <a href={setup.uri} className="self-start text-brand-ink hover:underline">{s.openApp}</a>
          <p>{s.step2}</p>
          {codeField("activer", s.enable)}
        </div>
      ) : (
        <Button type="button" variant="outline" className="self-start" disabled={pending} onClick={start}>{s.start}</Button>
      )}
    </section>
  );
}
