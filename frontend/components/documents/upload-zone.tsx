"use client";
import { useRef, useState } from "react";
import { Upload } from "lucide-react";
import { toast } from "sonner";
import { t } from "@/messages/fr";

const a = t.documents.admin;

function csrfToken() {
  return document.cookie.split("; ").find((c) => c.startsWith("csrftoken="))?.split("=")[1] ?? "";
}

type Result = { documents: unknown[]; avertissements: string[]; erreurs: string[] };

/** Sends PDFs with XMLHttpRequest, because fetch has no upload progress events. */
function send(files: File[], type: string, onProgress: (pct: number) => void): Promise<Result> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    files.forEach((f) => form.append("fichiers", f));
    form.append("type", type);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/documents/");
    xhr.withCredentials = true;
    xhr.setRequestHeader("X-CSRFToken", csrfToken());
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100));
    xhr.onload = () => {
      try {
        resolve(JSON.parse(xhr.responseText) as Result);
      } catch {
        reject(new Error(String(xhr.status)));
      }
    };
    xhr.onerror = () => reject(new Error("network"));
    xhr.send(form);
  });
}

export function UploadZone({ onDone }: { onDone: () => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [type, setType] = useState("ARTICLE");
  const [progress, setProgress] = useState<number | null>(null);
  const [over, setOver] = useState(false);

  async function upload(list: FileList | null) {
    const files = Array.from(list ?? []).slice(0, 20);
    if (!files.length) return;
    if (!csrfToken()) await fetch("/api/auth/csrf/", { credentials: "same-origin" });
    setProgress(0);
    try {
      const res = await send(files, type, setProgress);
      if (res.documents?.length) toast.success(a.uploadDone(res.documents.length));
      [...(res.avertissements ?? []), ...(res.erreurs ?? [])].forEach((m) => toast.warning(m));
    } catch {
      toast.error(t.common.states.error);
    } finally {
      setProgress(null);
      if (input.current) input.current.value = "";
      onDone();
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <label className="flex items-center gap-2 text-sm">
        {a.typeLabel}
        <select
          value={type}
          onChange={(e) => setType(e.target.value)}
          className="h-8 rounded-lg border border-input bg-background px-2 text-sm"
        >
          {t.documents.types.map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </label>
      <button
        type="button"
        onClick={() => input.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          upload(e.dataTransfer.files);
        }}
        disabled={progress !== null}
        className={`flex flex-col items-center gap-2 rounded-xl border-2 border-dashed p-8 text-sm text-muted-foreground transition-colors hover:bg-muted ${over ? "border-primary bg-muted" : "border-border"}`}
      >
        <Upload className="size-6" />
        <span className="font-medium text-foreground">{a.dropzone}</span>
        <span>{a.dropzoneHint}</span>
        {progress !== null && (
          <span className="mt-2 h-2 w-full max-w-sm overflow-hidden rounded-full bg-muted" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
            <span className="block h-full bg-primary transition-all" style={{ width: `${progress}%` }} />
          </span>
        )}
      </button>
      <input ref={input} type="file" accept="application/pdf" multiple hidden onChange={(e) => upload(e.target.files)} />
    </div>
  );
}
