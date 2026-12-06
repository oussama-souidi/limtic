import type { Metadata } from "next";
import { AskForm } from "@/components/documents/ask-form";
import { PageHeader } from "@/components/site/page-header";
import { api } from "@/lib/api/server";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.documents.qa.title };

export default async function QuestionsPage() {
  const { data: settings } = await api.GET("/api/parametres/");
  const q = t.documents.qa;
  return (
    <div className="flex max-w-4xl flex-col gap-6">
      <PageHeader title={q.title} description={q.description} />
      {settings?.qa_active ? <AskForm /> : <p className="text-muted-foreground">{q.disabled}</p>}
    </div>
  );
}
