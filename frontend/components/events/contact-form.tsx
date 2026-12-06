"use client";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { browserApi } from "@/lib/api/browser";
import { t } from "@/messages/fr";

const f = t.contact.form;

export function ContactForm() {
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const body = Object.fromEntries(["nom", "email", "sujet", "message", "site_web"].map((k) => [k, String(data.get(k) ?? "")]));
    setSending(true);
    const { response } = await browserApi.POST("/api/contact/", { body: body as never });
    setSending(false);
    if (response.ok) {
      setSent(true);
      toast.success(f.sent);
    } else {
      toast.error(response.status === 429 ? f.throttled : f.error);
    }
  }

  if (sent) return <p role="status" className="border-2 border-brand bg-wash p-4">{f.sent}</p>;
  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1 text-sm">
          {f.nom}
          <Input name="nom" required maxLength={150} autoComplete="name" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          {f.email}
          <Input name="email" type="email" required autoComplete="email" />
        </label>
      </div>
      <label className="flex flex-col gap-1 text-sm">
        {f.sujet}
        <Input name="sujet" required maxLength={200} />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        {f.message}
        <Textarea name="message" required rows={6} maxLength={5000} />
      </label>
      {/* Honeypot: invisible to humans and screen readers, filled by bots. */}
      <div aria-hidden className="absolute -left-[10000px] h-px w-px overflow-hidden">
        <label>
          {f.honeypot}
          <input name="site_web" tabIndex={-1} autoComplete="off" />
        </label>
      </div>
      <Button type="submit" disabled={sending} className="self-start">
        {sending ? f.sending : f.send}
      </Button>
    </form>
  );
}
