import { DataTable } from "../../components/DataTable";
import { DetailPanel } from "../../components/DetailPanel";
import { FilterBar } from "../../components/FilterBar";
import { PageHeader } from "../../components/PageHeader";
import { RunMatchButton } from "../../components/RunMatchButton";
import { SourceEvidencePanel } from "../../components/SourceEvidencePanel";
import { getBuyerRequest, getBuyerRequests } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function BuyerRequestsPage() {
  const payload = await getBuyerRequests();
  const selected = payload.data[0];
  const selectedDetail = selected ? (await getBuyerRequest(selected.id)).data : undefined;
  const detail = selectedDetail || selected;
  return (
    <section>
      <PageHeader title="Permintaan Pembeli/Penyewa" description="Data permintaan pembeli dan penyewa berisi budget, area minat, timeline, pembiayaan, dan status request." blockedReason={payload.blockedReason} />
      <FilterBar label="Filter permintaan" fields={["Area minat", "Budget max", "Tipe", "Timeline"]} />
      <DataTable
        rows={payload.data as unknown as Record<string, unknown>[]}
        columns={[
          { key: "preferred_area", label: "Area" },
          { key: "budget_min", label: "Budget Min" },
          { key: "budget_max", label: "Budget Max" },
          { key: "property_type", label: "Tipe" },
          { key: "request_type", label: "Tipe request" },
          { key: "timeline", label: "Timeline" },
          { key: "status", label: "Status", status: true },
          { key: "source_confidence", label: "Bukti" },
          { key: "has_raw_post_text", label: "Raw?" }
        ]}
      />
      <div className="mt-6">
        {detail ? (
          <DetailPanel
            title="Detail Permintaan Pembeli/Penyewa"
            status={detail.status}
            action={<RunMatchButton buyerRequestId={detail.id} />}
            rows={[
              { label: "Area", value: detail.preferred_area },
              { label: "Budget", value: `${detail.budget_min || "-"} - ${detail.budget_max || "-"}` },
              { label: "Tipe properti", value: detail.property_type },
              { label: "Tipe request", value: detail.request_type || "UNKNOWN" },
              { label: "Timeline", value: detail.timeline },
              { label: "Pembiayaan", value: detail.financing }
            ]}
          >
            <SourceEvidencePanel item={detail as unknown as Record<string, unknown>} />
          </DetailPanel>
        ) : (
          <DetailPanel title="Detail Permintaan Pembeli/Penyewa" rows={[{ label: "Status", value: "Belum ada permintaan pembeli/penyewa dari API" }]} />
        )}
      </div>
    </section>
  );
}
