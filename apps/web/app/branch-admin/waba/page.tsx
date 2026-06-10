import { getBranchWabaConfigs } from "../../../lib/api";
import { DataTable } from "../../../components/DataTable";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function BranchAdminWabaPage() {
  const payload = await getBranchWabaConfigs();
  return (
    <section>
      <PageHeader title="Konfigurasi WABA Cabang" description="Mapping tenant WABA resmi receive-only. Tidak ada QR WhatsApp personal, tidak ada Meta API call, dan outbound tetap nonaktif." blockedReason={payload.blockedReason} />
      <DataTable rows={payload.data} columns={[{ key: "display_name", label: "Config" }, { key: "phone_number_id", label: "Phone ID" }, { key: "phone_display_number", label: "Nomor tampil" }, { key: "status", label: "Status", status: true }, { key: "inbound_enabled", label: "Inbound" }, { key: "outbound_enabled", label: "Outbound" }]} />
      <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">Agen menjawab di webapp sebagai draft dan approval. Halaman ini tidak mengaktifkan pengiriman.</div>
    </section>
  );
}
