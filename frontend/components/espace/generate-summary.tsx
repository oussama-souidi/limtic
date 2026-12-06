"use client";
import { useState } from "react";
import { Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { send } from "@/lib/api/send";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Result = Schemas["ResumeGenere"];

/**
 * Drafts an abstract from a document's own text (local model, numbers checked, else key
 * sentences). Nothing is saved: the text goes into the field and the user decides.
 */
export function GenerateSummary({ url, langue, current, onText }: {
  url: string;
  /** Omitted: the document's own language. */
  langue?: "fr" | "en";
  /** Read when clicked, so a field typed into since the last render is not overwritten silently. */
  current: () => string;
  onText: (text: string) => void;
}) {
  const [pending, setPending] = useState(false);
  const [note, setNote] = useState("");
  const s = t.documents.verify.summary;

  async function run() {
    if (current().trim() && !window.confirm(s.replaceConfirm)) return;
    setPending(true);
    setNote("");
    const r = await send<Result>(url, "POST", langue ? { langue } : {});
    setPending(false);
    if (!r.ok) { toast.error(r.errors.detail ?? t.espace.toast.error); return; }
    if (r.data.source === "aucun" || !r.data.texte) { setNote(s.aucun); return; }
    onText(r.data.texte);
    setNote(r.data.source === "modele" ? s.modele : langue && r.data.langue !== langue ? s.extractifLangue : s.extractif);
  }

  return (
    <div className="flex flex-col gap-1">
      <Button type="button" variant="outline" size="sm" className="self-start" disabled={pending} onClick={run}>
        <Sparkles /> {pending ? s.pending : s.button}
      </Button>
      {note && <p role="status" className="text-xs text-muted-foreground">{note}</p>}
    </div>
  );
}
