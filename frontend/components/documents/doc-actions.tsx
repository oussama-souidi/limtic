"use client";
import { Copy, Download, FileCode } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { browserApi } from "@/lib/api/browser";
import { t } from "@/messages/fr";

const d = t.documents.detail;

/** Asks Django for a 10-minute signed link (visibility checked server-side), then follows it. */
export function DownloadButton({ id }: { id: number }) {
  async function download() {
    const { data } = await browserApi.GET("/api/documents/{id}/file/", { params: { path: { id } } });
    if (data?.url) window.location.assign(data.url);
    else toast.error(d.downloadError);
  }
  return (
    <Button onClick={download}>
      <Download /> {d.download}
    </Button>
  );
}

export function CiteButtons({ bibtex, citation }: { bibtex: string; citation: string }) {
  async function copy(text: string) {
    await navigator.clipboard.writeText(text);
    toast.success(d.copied);
  }
  return (
    <>
      <Button variant="outline" onClick={() => copy(bibtex)}>
        <FileCode /> {d.bibtex}
      </Button>
      <Button variant="outline" onClick={() => copy(citation)}>
        <Copy /> {d.cite}
      </Button>
    </>
  );
}
