"use client";
import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { PageHeader } from "@/components/site/page-header";
import { useMe } from "@/lib/auth";
import { t } from "@/messages/fr";

export default function EspacePage() {
  const me = useMe();
  const e = t.espace;
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={e.welcome(me.first_name || me.email)} description={e.role[me.role ?? "MEMBRE"]}>
        {me.membre_slug && (
          <Link href={`/chercheurs/${me.membre_slug}`} className={buttonVariants({ variant: "outline" })}>
            {e.myProfile}
          </Link>
        )}
      </PageHeader>
      {/* Dev A: dashboard widgets (stats by type, pending validations, upcoming events, recent changes). */}
      <p className="text-muted-foreground">{e.comingSoon}</p>
    </div>
  );
}
