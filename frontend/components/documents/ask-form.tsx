"use client";
import Link from "next/link";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { browserApi } from "@/lib/api/browser";
import type { Schemas } from "@/lib/api/types";
import { t } from "@/messages/fr";

type Answer = Schemas["AskResponse"];
const q = t.documents.qa;

/** "[1]" markers in the answer become links to the matching source below. */
function withCitations(text: string) {
  return text.split(/(\[\d+\])/).map((part, i) => {
    const n = part.match(/^\[(\d+)\]$/)?.[1];
    return n ? (
      <a key={i} href={`#source-${n}`} className="cote align-baseline hover:underline">{part}</a>
    ) : (
      part
    );
  });
}

export function AskForm() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const question = String(new FormData(e.currentTarget).get("question") ?? "").trim();
    if (question.length < 3) return;
    setBusy(true);
    setError("");
    const { data, response } = await browserApi.POST("/api/search/ask/", { body: { question } });
    setBusy(false);
    if (data) setAnswer(data);
    else setError(response.status === 429 ? q.throttled : response.status === 403 ? q.disabled : q.error);
  }

  return (
    <div className="flex flex-col gap-8">
      <form onSubmit={submit} className="flex flex-col gap-2">
        <label htmlFor="question" className="field-label text-muted-foreground">{q.label}</label>
        <div className="flex items-stretch border-2 border-foreground">
          <textarea
            id="question"
            name="question"
            required
            minLength={3}
            maxLength={500}
            rows={2}
            placeholder={q.placeholder}
            className="min-w-0 flex-1 resize-none bg-transparent px-4 py-3 text-lg outline-none placeholder:text-muted-foreground focus-visible:bg-wash"
          />
          <button
            type="submit"
            disabled={busy}
            aria-label={q.submit}
            className="grid w-16 place-items-center border-l-2 border-foreground bg-foreground text-background hover:bg-brand hover:text-on-brand focus-visible:bg-brand focus-visible:text-on-brand focus-visible:outline-none disabled:opacity-60"
          >
            <ArrowRight aria-hidden className="size-6" />
          </button>
        </div>
      </form>

      <div aria-live="polite">
        {busy && <p className="text-muted-foreground">{q.thinking}</p>}
        {error && <p role="alert" className="border-l-4 border-destructive bg-destructive/5 p-3 text-sm">{error}</p>}
        {!busy && answer && (
          <section className="flex flex-col gap-6">
            {answer.statut === "refus" && (
              <p className="border-l-4 border-warning bg-warning/5 p-3">{answer.reponse}</p>
            )}
            {answer.statut === "reponse" && (
              <div>
                <h2 className="field-label text-muted-foreground">{q.answer}</h2>
                <p className="mt-3 max-w-[70ch] text-lg leading-relaxed">{withCitations(answer.reponse)}</p>
                <p className="mt-3 border-l-4 border-warning bg-warning/5 p-3 text-sm">{answer.avertissement}</p>
              </div>
            )}
            {answer.statut === "extraits" && (
              <p className="border-l-4 border-rule bg-wash p-3 text-sm">{q.passagesHelp}</p>
            )}
            {answer.sources.length > 0 && (
              <div>
                <h2 className="field-label text-muted-foreground">
                  {answer.statut === "reponse" ? q.sources : q.passages}
                </h2>
                <ol className="mt-3 border-t border-rule">
                  {answer.sources.map((s) => (
                    <li key={s.n} id={`source-${s.n}`} className="grid gap-x-6 gap-y-1 border-b border-rule py-4 sm:grid-cols-[4rem_1fr]">
                      <p className="cote">
                        [{s.n}]
                        {s.page != null && <span className="block font-sans text-xs font-normal text-muted-foreground">{q.page(s.page)}</span>}
                      </p>
                      <div className="min-w-0">
                        <Link href={`/documents/${s.document_id}`} className="font-bold hover:underline">{s.titre}</Link>
                        <p className="mt-1 text-sm text-muted-foreground">{s.extrait}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
