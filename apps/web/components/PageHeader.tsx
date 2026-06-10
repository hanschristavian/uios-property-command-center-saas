export function PageHeader({ title, description, blockedReason }: { title: string; description: string; blockedReason?: string }) {
  return (
    <div className="mb-5 flex flex-col gap-2">
      <h1 className="text-2xl font-semibold text-ink">{title}</h1>
      <p className="max-w-3xl text-sm text-graphite">{description}</p>
      {blockedReason ? (
        <div className="mt-2 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm font-medium text-amber-900">
          Status API: {blockedReason}
        </div>
      ) : null}
    </div>
  );
}
