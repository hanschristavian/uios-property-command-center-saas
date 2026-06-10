import { DataTable } from "../../components/DataTable";
import { DetailPanel } from "../../components/DetailPanel";
import { PageHeader } from "../../components/PageHeader";
import { getMatches } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function MatchesPage() {
  const payload = await getMatches();
  const selected = payload.data[0];
  return (
    <section>
      <PageHeader title="Matching" description="Matching buyer-ke-listing secara deterministik dengan penjelasan skor. Tidak ada AI yang dibutuhkan untuk MVP." blockedReason={payload.blockedReason} />
      <DataTable
        rows={payload.data}
        columns={[
          { key: "buyer_request_id", label: "Request" },
          { key: "listing_id", label: "Listing" },
          { key: "score", label: "Score" },
          { key: "confidence", label: "Confidence" },
          { key: "status", label: "Status", status: true },
          { key: "score_breakdown", label: "Penjelasan" }
        ]}
      />
      <div className="mt-6">
        {selected ? (
          <DetailPanel
            title="Penjelasan Match Teratas"
            status={selected.status}
            rows={[
              { label: "Score", value: selected.score },
              { label: "Confidence", value: selected.confidence },
              { label: "Bukti positif", value: selected.score_breakdown?.explanations || [] },
              { label: "Alasan terblokir", value: selected.score_breakdown?.blocked_reasons || [] }
            ]}
          />
        ) : (
          <DetailPanel title="Penjelasan Match Teratas" rows={[{ label: "Status", value: "Belum ada match. Jalankan matching dari halaman Permintaan Pembeli/Penyewa." }]} />
        )}
      </div>
    </section>
  );
}
