import type { Metadata } from "next";
import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { PageHeader } from "@/components/site/page-header";
import { t } from "@/messages/fr";

export const metadata: Metadata = { title: t.common.notFound.title };

export default function NotFound() {
  const n = t.common.notFound;
  return (
    <>
      <PageHeader title={n.title} description={n.text} />
      <p className="cote mt-6">404</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <Link href="/recherche" className={buttonVariants()}>{n.search}</Link>
        <Link href="/" className={buttonVariants({ variant: "outline" })}>{n.home}</Link>
      </div>
    </>
  );
}
