export function FilterBar({ label, fields }: { label: string; fields: string[] }) {
  return (
    <div className="mb-4 rounded-md border border-line bg-white p-3 shadow-panel">
      <div className="mb-2 text-xs font-semibold uppercase text-graphite">{label}</div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {fields.map((field) => (
          <input
            key={field}
            readOnly
            placeholder={field}
            title="Permukaan filter demo: data backend live, filter client-side direncanakan untuk polish UI berikutnya."
            className="h-9 rounded-md border border-line bg-mist px-3 text-sm text-graphite"
          />
        ))}
      </div>
    </div>
  );
}
