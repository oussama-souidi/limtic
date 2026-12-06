"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Maximize2, MessageSquareText, X } from "lucide-react";
import { Chat } from "./chat";
import { t } from "@/messages/fr";

const q = t.documents.qa;
const OPEN = "limtic-qa-open";
// Pages where the bubble would duplicate or get in the way.
const HIDDEN = ["/questions", "/connexion", "/mot-de-passe-oublie", "/reinitialiser"];

/**
 * The question-answering assistant on every page, for signed-in users: a floating bubble at the
 * bottom right that opens a panel. (Raised with a shadow on request, unlike the ruled pages.) The conversation is the same as on /questions (sessionStorage),
 * so it follows the user from page to page.
 */
export function ChatBubble() {
  const pathname = usePathname();
  const [allowed, setAllowed] = useState(false);
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    // Signed in, and Q&A switched on by the super-admin. Re-checked on navigation (login/logout).
    let live = true;
    Promise.all([
      fetch("/api/auth/me/", { credentials: "same-origin" }).then((r) => r.ok, () => false),
      fetch("/api/parametres/").then((r) => (r.ok ? r.json() : null), () => null),
    ]).then(([me, settings]) => {
      if (live) setAllowed(Boolean(me && settings?.qa_active));
    });
    return () => { live = false; };
  }, [pathname]);

  useEffect(() => {
    try {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- restore once after mount (SSR has no storage)
      setOpen(sessionStorage.getItem(OPEN) === "1");
    } catch {
      // storage blocked: start closed
    }
  }, []);

  function toggle(next: boolean) {
    setOpen(next);
    try { sessionStorage.setItem(OPEN, next ? "1" : "0"); } catch { /* storage blocked */ }
    if (!next) button.current?.focus();
  }

  if (!allowed || HIDDEN.some((p) => pathname.startsWith(p))) return null;

  return (
    <>
      {open && (
        <div
          role="dialog"
          aria-label={q.title}
          onKeyDown={(e) => { if (e.key === "Escape") toggle(false); }}
          className="fixed right-6 bottom-24 z-40 flex h-[min(38rem,calc(100dvh-8rem))] w-[min(26rem,calc(100vw-2rem))] flex-col border-2 border-foreground bg-background shadow-2xl shadow-black/25 max-sm:right-4"
        >
          <div className="flex items-center justify-between gap-2 border-b-[3px] border-brand bg-wash px-3 py-2">
            <h2 className="font-display text-sm font-medium">{q.title}</h2>
            <div className="flex items-center gap-1">
              <Link href="/questions" onClick={() => toggle(false)} aria-label={q.fullPage} title={q.fullPage}
                className="grid size-8 place-items-center hover:bg-accent">
                <Maximize2 className="size-4" aria-hidden />
              </Link>
              <button type="button" onClick={() => toggle(false)} aria-label={q.close} title={q.close}
                className="grid size-8 place-items-center hover:bg-accent">
                <X className="size-4" aria-hidden />
              </button>
            </div>
          </div>
          <div className="min-h-0 flex-1">
            <Chat compact />
          </div>
        </div>
      )}
      <button
        ref={button}
        type="button"
        onClick={() => toggle(!open)}
        aria-expanded={open}
        aria-label={q.bubbleLabel}
        className="font-display fixed right-6 bottom-6 z-40 flex h-14 items-center gap-2 rounded-full border-2 border-foreground bg-brand px-5 text-sm font-medium text-on-brand shadow-xl shadow-black/30 transition-transform hover:-translate-y-0.5 hover:bg-brand-ink hover:text-background max-sm:right-4 max-sm:bottom-4 max-sm:size-14 max-sm:justify-center max-sm:px-0"
      >
        {open ? <X className="size-5" aria-hidden /> : <MessageSquareText className="size-5" aria-hidden />}
        <span className="max-sm:sr-only">{q.bubble}</span>
      </button>
    </>
  );
}
