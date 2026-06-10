export function BlockedAction({ label, reason }: { label: string; reason: string }) {
  return (
    <button
      disabled
      title={reason}
      className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-graphite disabled:cursor-not-allowed disabled:opacity-75"
    >
      {label}
    </button>
  );
}
