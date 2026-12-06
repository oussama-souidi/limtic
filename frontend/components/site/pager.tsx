import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { t } from "@/messages/fr";

/** Server-side pagination that keeps the current query string. */
export function Pager({
  page,
  pageSize,
  count,
  params,
}: {
  page: number;
  pageSize: number;
  count: number;
  params: Record<string, string | undefined>;
}) {
  const pages = Math.max(1, Math.ceil(count / pageSize));
  if (pages <= 1) return null;
  const href = (p: number) => {
    const q = new URLSearchParams(
      Object.entries({ ...params, page: String(p) }).filter(([, v]) => v) as [string, string][],
    );
    return `?${q}`;
  };
  return (
    <nav aria-label="Pagination" className="mt-6 flex items-center justify-between">
      {page <= 1 ? (
        <span aria-disabled className={buttonVariants({ variant: "outline", className: "opacity-50" })}>{t.common.actions.previous}</span>
      ) : (
        <Link className={buttonVariants({ variant: "outline" })} href={href(page - 1)}>{t.common.actions.previous}</Link>
      )}
      <span className="text-sm text-muted-foreground">
        {page} / {pages}
      </span>
      {page >= pages ? (
        <span aria-disabled className={buttonVariants({ variant: "outline", className: "opacity-50" })}>{t.common.actions.next}</span>
      ) : (
        <Link className={buttonVariants({ variant: "outline" })} href={href(page + 1)}>{t.common.actions.next}</Link>
      )}
    </nav>
  );
}
