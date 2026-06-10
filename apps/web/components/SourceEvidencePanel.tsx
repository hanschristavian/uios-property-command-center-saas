import { formatCell } from "./DataTable";

export function SourceEvidencePanel({
  title = "Bukti sumber",
  item,
  disclaimer
}: {
  title?: string;
  item: Record<string, unknown>;
  disclaimer?: string;
}) {
  const raw = item.raw_post_text || item.raw_inbound_text;
  return (
    <div className="rounded-md border border-line bg-mist p-3 text-sm">
      <div className="text-xs font-semibold uppercase text-graphite">{title}</div>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <Evidence label="Chat" value={item.source_chat} />
        <Evidence label="Waktu" value={item.source_timestamp} />
        <Evidence label="Confidence" value={item.source_confidence} />
        <Evidence label="Batch import" value={item.import_batch_id} />
        <Evidence label="Key pesan" value={shortValue(item.source_message_key)} />
        <Evidence label="Fingerprint" value={shortValue(item.sold_comp_fingerprint)} />
        <Evidence label="Tipe bukti" value={item.evidence_type} />
      </div>
      {raw ? (
        <details className="mt-3">
          <summary className="cursor-pointer text-xs font-semibold text-ink">Teks sumber mentah</summary>
          <pre className="mt-2 whitespace-pre-wrap rounded-md border border-line bg-white p-3 text-xs text-ink">{String(raw)}</pre>
        </details>
      ) : item.has_raw_post_text || item.has_raw_inbound_text ? (
        <div className="mt-3 text-xs text-graphite">Teks sumber mentah tersedia di endpoint detail.</div>
      ) : null}
      {disclaimer ? <div className="mt-3 text-xs font-medium text-amber-950">{disclaimer}</div> : null}
    </div>
  );
}

function Evidence({ label, value }: { label: string; value: unknown }) {
  return (
    <div>
      <div className="text-[11px] font-semibold uppercase text-graphite">{label}</div>
      <div className="mt-1 text-ink">{formatCell(value)}</div>
    </div>
  );
}

function shortValue(value: unknown) {
  const text = String(value || "");
  if (text.length <= 28) return text;
  return `${text.slice(0, 12)}...${text.slice(-8)}`;
}
