import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { t } from "@/messages/fr";

export function EspaceTitle({ title, back, children }: { title: string; back?: string; children?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 border-b border-foreground pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        {back && (
          <Link href={back} className="mb-2 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground">
            <ArrowLeft className="size-4" /> {t.espace.actions.back}
          </Link>
        )}
        <h1 className="font-display text-2xl font-medium md:text-3xl">{title}</h1>
      </div>
      {children && <div className="flex flex-wrap gap-2">{children}</div>}
    </div>
  );
}
