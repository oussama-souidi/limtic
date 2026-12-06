"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowUp, RotateCcw } from "lucide-react";
import { browserApi } from "@/lib/api/browser";
import type { Schemas } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

type Answer = Schemas["AskResponse"];
type Turn = { id: number; question: string; answer?: Answer; error?: string };
const q = t.documents.qa;
// One conversation per browser tab, shared by the floating bubble and the /questions page.
const STORE = "limtic-qa-conversation-v1";
const SENT_TURNS = 6;

function load(): Turn[] {
  try {
    const raw = sessionStorage.getItem(STORE);
    return raw ? (JSON.parse(raw) as Turn[]).filter((x) => x.answer || x.error) : [];
  } catch {
    return [];
  }
}

function save(turns: Turn[]) {
  try {
    sessionStorage.setItem(STORE, JSON.stringify(turns));
  } catch {
    // Private mode or full storage: the conversation still works, it just won't survive a reload.
  }
}

/** "[1]" markers in an answer become links to that turn's sources. */
function withCitations(text: string, turn: number) {
  return text.split(/(\[\d+\])/).map((part, i) => {
    const n = part.match(/^\[(\d+)\]$/)?.[1];
    return n ? (
      <a key={i} href={`#src-${turn}-${n}`} className="cote align-baseline hover:underline">{part}</a>
    ) : (
      part
    );
  });
}

function AnswerBlock({ turn, compact }: { turn: Turn; compact: boolean }) {
  const a = turn.answer;
  if (turn.error) return <p role="alert" className="border-l-4 border-destructive bg-destructive/5 p-3 text-sm">{turn.error}</p>;
  if (!a) return null;
  return (
    <div className="flex flex-col gap-2">
      {a.statut === "refus" && <p className="border-l-4 border-warning bg-warning/5 p-3 text-sm">{a.reponse}</p>}
      {a.statut === "reponse" && (
        <>
          <p className={cn("leading-relaxed", compact ? "text-sm" : "max-w-measure text-base")}>{withCitations(a.reponse, turn.id)}</p>
          <p className="text-xs text-warning">{a.avertissement}</p>
        </>
      )}
      {a.statut === "extraits" && <p className="text-xs text-muted-foreground">{q.passagesHelp}</p>}
      {a.sources.length > 0 && (
        <details open={!compact || a.statut === "extraits"} className="text-sm">
          <summary className="cursor-pointer text-xs text-brand-ink hover:underline">
            {a.statut === "reponse" ? q.showSources(a.sources.length) : q.passages}
          </summary>
          <ol className="mt-2 border-t border-rule">
            {a.sources.map((s) => (
              <li key={s.n} id={`src-${turn.id}-${s.n}`} className="grid grid-cols-[2.5rem_1fr] gap-x-3 border-b border-rule py-2">
                <span className="cote">[{s.n}]{s.page != null && <span className="block font-sans text-[0.6875rem] text-muted-foreground">{q.page(s.page)}</span>}</span>
                <span className="min-w-0">
                  <Link href={`/documents/${s.document_id}`} className="font-bold hover:underline">{s.titre}</Link>
                  <span className="mt-0.5 line-clamp-3 block text-xs text-muted-foreground">{s.extrait}</span>
                </span>
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}

/**
 * Question-answering conversation over the public documents. Earlier exchanges are sent with
 * each question so follow-ups ("et pour l'IRM ?") are understood; answers still come only from
 * the cited public sources. `compact` is the floating panel, otherwise the full page.
 */
export function Chat({ compact = false }: { compact?: boolean }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [draft, setDraft] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- restore once from sessionStorage after mount (SSR has no storage)
    setTurns(load());
  }, []);
  useEffect(() => {
    if (!busy) return;
    const id = setInterval(() => setElapsed((n) => n + 1), 1000);
    return () => clearInterval(id);
  }, [busy]);
  useEffect(() => {
    // Block body: newer browsers return a Promise from scrollIntoView, which React would take
    // for a cleanup function.
    end.current?.scrollIntoView({ block: "end" });
  }, [turns.length, busy]);

  const ask = useCallback(async (question: string) => {
    const historique = turns
      .filter((x) => x.answer)
      .slice(-SENT_TURNS)
      .map((x) => ({ question: x.question, reponse: x.answer?.statut === "reponse" ? x.answer.reponse : "" }));
    const id = Date.now();
    setElapsed(0);
    setBusy(true);
    setTurns((cur) => [...cur, { id, question }]);
    const { data, response } = await browserApi.POST("/api/search/ask/", { body: { question, historique } });
    const done: Turn = data
      ? { id, question, answer: data }
      : { id, question, error: response.status === 429 ? q.throttled : response.status === 403 ? q.disabled : q.error };
    setBusy(false);
    setTurns((cur) => {
      const next = cur.map((x) => (x.id === id ? done : x));
      save(next);
      return next;
    });
    input.current?.focus();
  }, [turns]);

  function submit(e?: React.FormEvent) {
    e?.preventDefault();
    const question = draft.trim();
    if (question.length < 3 || busy) return;
    setDraft("");
    ask(question);
  }

  function reset() {
    setTurns([]);
    save([]);
    input.current?.focus();
  }

  return (
    <div className={cn("flex min-h-0 flex-col", compact ? "h-full" : "gap-6")}>
      <div aria-live="polite" className={cn("flex flex-col gap-5", compact && "min-h-0 flex-1 overflow-y-auto p-4")}>
        {turns.length === 0 && <p className="text-sm text-muted-foreground">{q.empty}</p>}
        {turns.map((turn) => (
          <section key={turn.id} aria-label={turn.question} className="flex flex-col gap-2">
            <p className="self-end border border-rule bg-wash px-3 py-2 text-sm">
              <span className="field-label mb-0.5 block text-muted-foreground">{q.you}</span>
              {turn.question}
            </p>
            {turn.answer || turn.error ? (
              <div>
                <span className="field-label mb-1 block text-brand-ink">{q.assistant}</span>
                <AnswerBlock turn={turn} compact={compact} />
              </div>
            ) : (
              <p role="status" className="flex items-baseline gap-3 text-sm text-muted-foreground">
                <span className="inline-block size-2.5 animate-pulse bg-brand" aria-hidden />
                {elapsed < 2 ? q.thinking : q.drafting}
                <span className="cote">{q.elapsed(elapsed)}</span>
              </p>
            )}
          </section>
        ))}
        <div ref={end} />
      </div>

      <form onSubmit={submit} className={cn("flex flex-col gap-1.5", compact && "border-t-2 border-foreground p-3")}>
        {!compact && <label htmlFor="question" className="field-label text-muted-foreground">{q.label}</label>}
        <div className="flex items-stretch border-2 border-foreground">
          <textarea
            id={compact ? "question-bubble" : "question"}
            ref={input}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              // Enter sends, Shift+Enter breaks the line (chat convention).
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                submit();
              }
            }}
            maxLength={500}
            rows={compact ? 2 : 2}
            aria-label={q.label}
            aria-describedby={compact ? undefined : "question-hint"}
            placeholder={turns.length ? q.followUp : q.placeholder}
            className={cn("min-w-0 flex-1 resize-none bg-transparent px-3 py-2 outline-none placeholder:text-muted-foreground focus-visible:bg-wash", compact ? "text-sm" : "text-lg")}
          />
          <button
            type="submit"
            disabled={busy || draft.trim().length < 3}
            aria-label={q.submit}
            className="grid w-12 shrink-0 place-items-center border-l-2 border-foreground bg-foreground text-background hover:bg-brand hover:text-on-brand focus-visible:bg-brand focus-visible:text-on-brand focus-visible:outline-none disabled:opacity-50"
          >
            <ArrowUp aria-hidden className="size-5" />
          </button>
        </div>
        <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
          <span id={compact ? undefined : "question-hint"}>{turns.length ? q.contextNote : q.enterHint}</span>
          {turns.length > 0 && (
            <button type="button" onClick={reset} disabled={busy} className="inline-flex shrink-0 items-center gap-1 text-brand-ink hover:underline disabled:opacity-50">
              <RotateCcw className="size-3" aria-hidden /> {q.newConversation}
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
