"use client";
import { Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { Page } from "@/lib/api/send";
import { cn } from "@/lib/utils";
import { t } from "@/messages/fr";

export type Column<T> = { header: string; cell: (row: T) => React.ReactNode; className?: string };

/** Server-paginated table: the parent owns page/search state and passes the fetched page. */
export function DataTable<T extends { id?: number | string }>({
  columns,
  data,
  error,
  page,
  pageSize,
  onPage,
  search,
  onSearch,
  toolbar,
  onRowClick,
  empty,
}: {
  columns: Column<T>[];
  data: Page<T> | T[] | null;
  error?: boolean;
  page?: number;
  pageSize?: number;
  onPage?: (p: number) => void;
  search?: string;
  onSearch?: (q: string) => void;
  toolbar?: React.ReactNode;
  onRowClick?: (row: T) => void;
  /** Empty-state text that says what to do; defaults to “Aucun résultat.” */
  empty?: React.ReactNode;
}) {
  const rows = Array.isArray(data) ? data : data?.results;
  const count = Array.isArray(data) ? data.length : (data?.count ?? 0);
  const pages = pageSize ? Math.max(1, Math.ceil(count / pageSize)) : 1;
  return (
    <div className="flex flex-col gap-3">
      {(onSearch || toolbar) && (
        <div className="flex flex-wrap items-center gap-2">
          {onSearch && (
            <form
              role="search"
              className="relative min-w-56 flex-1"
              onSubmit={(e) => {
                e.preventDefault();
                onSearch(String(new FormData(e.currentTarget).get("q") ?? ""));
              }}
            >
              <label className="sr-only" htmlFor="table-search">{t.common.actions.search}</label>
              <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
              <Input id="table-search" name="q" defaultValue={search} className="h-9 pl-8" placeholder={`${t.common.actions.search}…`} />
            </form>
          )}
          {toolbar}
        </div>
      )}
      <div className="overflow-x-auto border-t-2 border-foreground">
        <Table>
          <TableHeader>
            <TableRow>
              {columns.map((c) => (
                <TableHead key={c.header} className={c.className}>{c.header}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {error ? (
              <TableRow><TableCell colSpan={columns.length} className="py-8 text-center text-destructive">{t.common.states.error}</TableCell></TableRow>
            ) : !rows ? (
              Array.from({ length: 4 }, (_, i) => (
                <TableRow key={i}><TableCell colSpan={columns.length}><Skeleton className="h-5 w-full" /></TableCell></TableRow>
              ))
            ) : rows.length === 0 ? (
              <TableRow><TableCell colSpan={columns.length} className="py-8 text-center text-muted-foreground">{empty ?? t.common.states.empty}</TableCell></TableRow>
            ) : (
              rows.map((row, i) => (
                <TableRow
                  key={row.id ?? i}
                  className={onRowClick ? "cursor-pointer focus-visible:bg-wash" : undefined}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                  // Clickable rows are reachable and openable from the keyboard too.
                  tabIndex={onRowClick ? 0 : undefined}
                  onKeyDown={onRowClick ? (e) => { if (e.key === "Enter" && e.target === e.currentTarget) onRowClick(row); } : undefined}
                >
                  {columns.map((c) => (
                    <TableCell key={c.header} className={cn("whitespace-normal", c.className)}>{c.cell(row)}</TableCell>
                  ))}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
      {onPage && page && pages > 1 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>{t.espace.table.total(count)}</span>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>{t.common.actions.previous}</Button>
            <span>{page} / {pages}</span>
            <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>{t.common.actions.next}</Button>
          </div>
        </div>
      )}
    </div>
  );
}
