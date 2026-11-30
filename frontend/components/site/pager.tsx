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
      <Link
        aria-disabled={page <= 1}
        className={buttonVariants({ variant: "outline", className: page <= 1 ? "pointer-events-none opacity-50" : "" })}
        href={href(page - 1)}
      >
        {t.common.actions.previous}
      </Link>
      <span className="text-sm text-muted-foreground">
        {page} / {pages}
      </span>
      <Link
        aria-disabled={page >= pages}
        className={buttonVariants({ variant: "outline", className: page >= pages ? "pointer-events-none opacity-50" : "" })}
        href={href(page + 1)}
      >
        {t.common.actions.next}
      </Link>
    </nav>
  );
}
