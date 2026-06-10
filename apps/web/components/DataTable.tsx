import { StatusBadge } from "./StatusBadge";

export function DataTable({ rows, columns }: { rows: Record<string, unknown>[]; columns: { key: string; label: string; status?: boolean }[] }) {
  return (
    <div className="overflow-hidden rounded-md border border-line bg-white shadow-panel">
      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-sm">
          <thead className="bg-mist text-left text-xs uppercase text-graphite">
            <tr>
              {columns.map((column) => (
                <th key={column.key} className="border-b border-line px-4 py-3 font-semibold">
                  {column.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="px-4 py-8 text-center text-graphite">
                  Tidak ada data dari API.
                </td>
              </tr>
            ) : (
              rows.map((row, index) => (
                <tr key={`${row.id || index}`} className="border-b border-line last:border-0">
                  {columns.map((column) => (
                    <td key={column.key} className="max-w-[18rem] px-4 py-3 align-top text-ink">
                      {column.status ? <StatusBadge value={String(row[column.key] || "")} /> : formatCell(row[column.key])}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function formatCell(value: unknown) {
  if (value === null || value === undefined || value === "") return <span className="text-graphite">-</span>;
  if (typeof value === "number") return new Intl.NumberFormat("id-ID").format(value);
  if (Array.isArray(value)) return <span>{value.map((item) => (typeof item === "string" ? item : "terstruktur")).join(", ") || "-"}</span>;
  if (typeof value === "object") return <span className="text-graphite">terstruktur</span>;
  return String(value);
}
