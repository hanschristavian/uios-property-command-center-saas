import { DataTable } from "../../components/DataTable";
import { MetricPanel } from "../../components/MetricPanel";
import { PageHeader } from "../../components/PageHeader";
import { SourceEvidencePanel } from "../../components/SourceEvidencePanel";
import { getDealRadar } from "../../lib/api";

export const dynamic = "force-dynamic";

const sectionLabels: Record<string, string> = {
  BEST_ACTIVE_DEALS: "Deal Aktif Terbaik",
  FAIR_NEGOTIATION: "Negosiasi Wajar",
  OVERPRICED: "Terlalu Mahal",
  INSUFFICIENT_EVIDENCE: "Bukti Kurang"
};

export default async function DealRadarPage() {
  const payload = await getDealRadar();
  const sections = payload.data.sections || {};
  const summary = payload.data.summary || {};
  const firstEvidence = Object.values(sections).flat().find((item) => item.listing?.source_message_key || item.listing?.raw_post_text || item.result?.included_comps);
  return (
    <section>
      <PageHeader title="Radar Deal" description="Decision support berbasis sold comps untuk kandidat under-market, negosiasi wajar, listing terlalu mahal, dan gap bukti." blockedReason={payload.blockedReason} />
      <div className="mb-4 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-950">
        {payload.data.disclaimer || "Decision support saja; bukan valuasi pasti atau appraisal legal."}
      </div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {Object.keys(sectionLabels).map((section) => (
          <MetricPanel key={section} label={sectionLabels[section]} value={summary[section] || 0} />
        ))}
      </div>
      <div className="mt-6 grid gap-6">
        {Object.entries(sectionLabels).map(([section, label]) => {
          const rows = (sections[section] || []).map((item) => ({
            title: item.listing?.title,
            area: item.listing?.area,
            price: item.listing?.price,
            verdict: item.result?.verdict,
            confidence: item.result?.confidence,
            median_sold_price: item.result?.median_sold_price,
            discount_to_median_pct: item.result?.discount_to_median_pct,
            warnings: item.result?.warnings,
            source_confidence: item.listing?.source_confidence,
            sold_comp_evidence: item.result?.included_comp_evidence
          }));
          return (
            <div key={section}>
              <h2 className="mb-3 text-base font-semibold text-ink">{label}</h2>
              <DataTable
                rows={rows as Record<string, unknown>[]}
                columns={[
                  { key: "title", label: "Listing" },
                  { key: "area", label: "Area" },
                  { key: "price", label: "Harga Minta" },
                  { key: "verdict", label: "Verdict", status: true },
                  { key: "confidence", label: "Confidence" },
                  { key: "median_sold_price", label: "Median Terjual" },
                  { key: "discount_to_median_pct", label: "Delta %" },
                  { key: "warnings", label: "Warning" },
                  { key: "source_confidence", label: "Bukti" },
                  { key: "sold_comp_evidence", label: "Bukti Comp" }
                ]}
              />
            </div>
          );
        })}
      </div>
      {firstEvidence?.listing ? (
        <div className="mt-6">
          <SourceEvidencePanel
            title="Bukti sumber Radar Deal"
            item={firstEvidence.listing as unknown as Record<string, unknown>}
            disclaimer="Bukti sold comps adalah decision support saja dan bukan valuasi yang dijamin."
          />
        </div>
      ) : null}
    </section>
  );
}
