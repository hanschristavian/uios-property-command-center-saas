import { DataTable } from "../../components/DataTable";
import { MetricPanel } from "../../components/MetricPanel";
import { PageHeader } from "../../components/PageHeader";
import { getAreaAnalytics, getHqAnalytics, getPipelineAnalytics } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function HqPage() {
  const [payload, pipelinePayload, areasPayload] = await Promise.all([getHqAnalytics(), getPipelineAnalytics(), getAreaAnalytics()]);
  const branches = (payload.data.branch_comparison || []) as Record<string, unknown>[];
  const pipeline = pipelinePayload.data;
  const areas = (areasPayload.data.areas || []) as Record<string, unknown>[];
  const blockedReason = payload.blockedReason || pipelinePayload.blockedReason || areasPayload.blockedReason;
  return (
    <section>
      <PageHeader title="Dashboard HQ" description="Rollup enterprise untuk perbandingan cabang, ringkasan pipeline, supply/demand area, dan bukti sold comp." blockedReason={blockedReason} />
      <div className="mb-4 rounded-md border border-line bg-white p-3 shadow-panel">
        <div className="text-xs font-semibold uppercase text-graphite">Pilihan Cabang</div>
        <select disabled className="mt-2 h-9 rounded-md border border-line bg-mist px-3 text-sm text-graphite" title="Rollup HQ saat ini menampilkan semua cabang dalam organisasi. Switching interaktif direncanakan untuk polish UI berikutnya.">
          <option>Semua cabang dalam organisasi</option>
        </select>
      </div>
      <div className="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricPanel label="Cabang" value={branches.length} detail="Rollup per organisasi" />
        <MetricPanel label="Tahap Lead" value={Object.values(pipeline.leads_by_stage || {}).reduce((sum, value) => sum + value, 0)} detail="Pipeline per organisasi" />
        <MetricPanel label="Listing aktif" value={(pipeline.listings_by_status || {}).ACTIVE || 0} detail="Sinyal supply" />
        <MetricPanel label="Permintaan buyer" value={Object.values(pipeline.buyer_requests_by_status || {}).reduce((sum, value) => sum + value, 0)} detail="Sinyal demand" />
      </div>
      <DataTable
        rows={branches}
        columns={[
          { key: "name", label: "Cabang" },
          { key: "city", label: "Kota" },
          { key: "status", label: "Status", status: true },
          { key: "overdue_followups", label: "Terlambat" },
          { key: "waba_needs_reply", label: "Perlu Dibalas" },
          { key: "approvals_pending", label: "Approval" },
          { key: "match_opportunities", label: "Match" }
        ]}
      />
      <div className="mt-6">
        <h2 className="mb-3 text-base font-semibold text-ink">Supply / Demand Area</h2>
        <DataTable
          rows={areas}
          columns={[
            { key: "area", label: "Area" },
            { key: "buyer_demand", label: "Demand Buyer" },
            { key: "active_supply", label: "Supply Aktif" },
            { key: "buyer_budget_min", label: "Buyer Budget Min" },
            { key: "buyer_budget_max", label: "Buyer Budget Max" },
            { key: "listing_price_min", label: "Harga Listing Min" },
            { key: "listing_price_max", label: "Harga Listing Max" },
            { key: "sold_comp_evidence_count", label: "Sold Comps" }
          ]}
        />
      </div>
    </section>
  );
}
