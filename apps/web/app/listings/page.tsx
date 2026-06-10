import { BlockedAction } from "../../components/BlockedAction";
import { DataTable } from "../../components/DataTable";
import { DetailPanel } from "../../components/DetailPanel";
import { FilterBar } from "../../components/FilterBar";
import { PageHeader } from "../../components/PageHeader";
import { SourceEvidencePanel } from "../../components/SourceEvidencePanel";
import { getDealRadar, getListing, getListings } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function ListingsPage() {
  const [payload, radar] = await Promise.all([getListings(), getDealRadar()]);
  const selected = payload.data[0];
  const selectedDetail = selected ? (await getListing(selected.id)).data : undefined;
  const detail = selectedDetail || selected;
  const radarRows = Object.values(radar.data.sections || {}).flat();
  const valueCheck = radarRows.find((row) => row.listing?.id === selected?.id);
  return (
    <section>
      <PageHeader title="Listing" description="Listing intelligence yang bisa dicari berdasarkan area, harga minta, spesifikasi, freshness, dan status." blockedReason={payload.blockedReason} />
      <FilterBar label="Filter listing" fields={["Area", "Budget min", "Budget max", "Status"]} />
      <DataTable
        rows={payload.data as unknown as Record<string, unknown>[]}
        columns={[
          { key: "title", label: "Listing" },
          { key: "area", label: "Area" },
          { key: "price", label: "Harga" },
          { key: "property_type", label: "Tipe" },
          { key: "freshness_status", label: "Freshness" },
          { key: "status", label: "Status", status: true },
          { key: "source_chat", label: "Sumber" },
          { key: "source_confidence", label: "Bukti" },
          { key: "has_raw_post_text", label: "Raw?" }
        ]}
      />
      <div className="mt-6">
        {detail ? (
          <DetailPanel
            title={detail.title}
            status={detail.status}
            action={<BlockedAction label="CTA match dibatasi" reason="Pilih permintaan buyer dan jalankan matching deterministik dari workflow buyer request." />}
            rows={[
              { label: "Area", value: detail.area },
              { label: "Harga minta", value: detail.price },
              { label: "Tipe", value: detail.property_type },
              { label: "LT / LB", value: `${detail.land_size || "-"} / ${detail.building_size || "-"}` },
              { label: "KT / KM", value: `${detail.bedrooms || "-"} / ${detail.bathrooms || "-"}` },
              { label: "Freshness", value: detail.freshness_status },
              { label: "Value check", value: valueCheck?.result?.verdict || "Jalankan bukti sold-comps" },
              { label: "Catatan valuasi", value: radar.data.disclaimer || "Decision support saja; bukan valuasi yang dijamin." }
            ]}
          >
            <SourceEvidencePanel item={detail as unknown as Record<string, unknown>} />
          </DetailPanel>
        ) : (
          <DetailPanel title="Detail Listing" rows={[{ label: "Status", value: "Belum ada listing dari API" }]} />
        )}
      </div>
    </section>
  );
}
