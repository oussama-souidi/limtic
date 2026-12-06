import { t } from "@/messages/fr";

type Row = { cle: string; libelle: string; nombre: number };

/**
 * One-series bar chart in plain HTML: magnitude only, so one fill (brand green) and the value
 * written in ink beside each bar. `columns` draws years left to right; otherwise bars are
 * horizontal with the label on the left. A table of the same numbers sits under it.
 */
export function BarChart({ id, title, note, rows, columns = false }: {
  id: string;
  title: string;
  note?: string;
  rows: Row[];
  columns?: boolean;
}) {
  const max = Math.max(1, ...rows.map((r) => r.nombre));
  const s = t.public.stats;
  return (
    <section aria-labelledby={id} className="min-w-0">
      <h2 id={id} className="field-label border-b border-foreground pb-2 text-muted-foreground">{title}</h2>
      {note && <p className="mt-2 text-xs text-muted-foreground">{note}</p>}
      {rows.length === 0 ? (
        <p className="py-4 text-sm text-muted-foreground">{s.empty}</p>
      ) : columns ? (
        <ol aria-hidden className="mt-4 flex h-48 items-end gap-0.5 border-b border-rule">
          {rows.map((r) => (
            <li key={r.cle} title={`${r.libelle} : ${r.nombre}`} className="group flex h-full min-w-0 flex-1 flex-col justify-end hover:bg-wash">
              <span className="text-center text-xs tabular-nums">{r.nombre || ""}</span>
              <span className="mt-1 block bg-brand group-hover:bg-brand-ink" style={{ height: `${(r.nombre / max) * 85}%` }} />
            </li>
          ))}
        </ol>
      ) : (
        <ul aria-hidden className="mt-3 flex flex-col gap-0.5">
          {rows.map((r) => (
            <li key={r.cle} title={`${r.libelle} : ${r.nombre}`} className="group grid grid-cols-[minmax(0,11rem)_1fr] items-center gap-3 py-1 hover:bg-wash">
              <span className="truncate text-sm">{r.libelle}</span>
              <span className="flex items-center gap-2">
                <span className="h-4 bg-brand group-hover:bg-brand-ink" style={{ width: `${(r.nombre / max) * 85}%` }} />
                <span className="text-xs tabular-nums">{r.nombre}</span>
              </span>
            </li>
          ))}
        </ul>
      )}
      {columns && rows.length > 0 && (
        <p aria-hidden className="mt-1 flex justify-between text-xs text-muted-foreground tabular-nums">
          <span>{rows[0].libelle}</span>
          <span>{rows[rows.length - 1].libelle}</span>
        </p>
      )}
      {/* The chart is aria-hidden: screen readers and keyboard users get the table. */}
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-brand-ink hover:underline">{s.table}</summary>
        <table className="mt-2 w-full text-left">
          <thead>
            <tr className="border-b border-rule">
              <th scope="col" className="py-1 font-normal text-muted-foreground">{s.category}</th>
              <th scope="col" className="py-1 text-right font-normal text-muted-foreground">{s.value}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.cle} className="border-b border-rule">
                <th scope="row" className="py-1 font-normal">{r.libelle}</th>
                <td className="py-1 text-right tabular-nums">{r.nombre}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
