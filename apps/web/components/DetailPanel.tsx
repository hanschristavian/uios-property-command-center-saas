import { formatCell } from "./DataTable";
import { StatusBadge } from "./StatusBadge";

export function DetailPanel({
  title,
  rows,
  status,
  action,
  children
}: {
  title: string;
  rows: { label: string; value: unknown }[];
  status?: string | null;
  action?: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <div className="rounded-md border border-line bg-white p-4 shadow-panel">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-ink">{title}</h2>
          {status ? <div className="mt-2"><StatusBadge value={status} /></div> : null}
        </div>
        {action ? <div>{action}</div> : null}
      </div>
      <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
        {rows.map((row) => (
          <div key={row.label} className="border-t border-line pt-3">
            <dt className="text-xs font-semibold uppercase text-graphite">{row.label}</dt>
            <dd className="mt-1 text-ink">{formatCell(row.value)}</dd>
          </div>
        ))}
      </dl>
      {children ? <div className="mt-4">{children}</div> : null}
    </div>
  );
}
