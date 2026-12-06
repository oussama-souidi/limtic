"use client";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { PageHeader } from "@/components/site/page-header";
import type { ContactMessage } from "@/components/documents/types";
import { formatDate } from "@/components/events/format";
import { browserApi } from "@/lib/api/browser";
import { t } from "@/messages/fr";

const a = t.contact.admin;

export default function MessagesPage() {
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [messages, setMessages] = useState<ContactMessage[] | null>(null);

  const load = useCallback(async () => {
    const { data } = await browserApi.GET("/api/contact/", {
      params: { query: { lu: unreadOnly ? false : undefined, page_size: 100 } },
    });
    setMessages(data?.results ?? []);
  }, [unreadOnly]);
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- fetch on mount and filter change
    load();
  }, [load]);

  async function setRead(m: ContactMessage, lu: boolean) {
    const { error } = await browserApi.PATCH("/api/contact/{id}/", { params: { path: { id: m.id } }, body: { lu } });
    if (error) return toast.error(t.common.states.error);
    load();
  }

  async function remove(m: ContactMessage) {
    await browserApi.DELETE("/api/contact/{id}/", { params: { path: { id: m.id } } });
    load();
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={a.title} description={a.description} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} />
        {a.unreadOnly}
      </label>
      {messages === null ? (
        <p className="text-muted-foreground">{t.common.states.loading}</p>
      ) : messages.length === 0 ? (
        <p className="py-8 text-center text-muted-foreground">{a.empty}</p>
      ) : (
        <ul className="border-t border-rule">
          {messages.map((m) => (
            <li key={m.id} className={`border-b border-rule py-4 ${m.lu ? "" : "border-l-4 border-l-brand pl-3"}`}>
              <details onToggle={(e) => (e.currentTarget.open && !m.lu ? setRead(m, true) : undefined)}>
                <summary className="flex cursor-pointer flex-wrap items-center gap-2">
                  {!m.lu && <Badge>{a.unread}</Badge>}
                  <span className="font-medium">{m.sujet}</span>
                  <span className="text-sm text-muted-foreground">
                    {m.nom} · {formatDate(m.recu_le, true)}
                  </span>
                </summary>
                <p className="mt-3 whitespace-pre-wrap text-sm">{m.message}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <a href={`mailto:${m.email}?subject=${encodeURIComponent(`Re: ${m.sujet}`)}`} className={buttonVariants({ size: "sm" })}>
                    {a.reply}
                  </a>
                  <Button size="sm" variant="outline" onClick={() => setRead(m, !m.lu)}>
                    {m.lu ? a.markUnread : a.markRead}
                  </Button>
                  <Button size="sm" variant="destructive" onClick={() => remove(m)}>
                    {a.delete}
                  </Button>
                </div>
              </details>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
