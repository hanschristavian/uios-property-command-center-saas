import { DataTable } from "../../../components/DataTable";
import { PageHeader } from "../../../components/PageHeader";
import { getBranchAuthEmailEvents } from "../../../lib/api";

export const dynamic = "force-dynamic";

export default async function BranchAdminAuthEmailEventsPage() {
  const payload = await getBranchAuthEmailEvents();
  return (
    <section>
      <PageHeader title="Riwayat Email Auth" description="Riwayat reset dan invite email delivery yang bisa diaudit. Live email nonaktif sampai provider future dikonfigurasi." blockedReason={payload.blockedReason} />
      <DataTable
        rows={payload.data}
        columns={[
          { key: "recipient_email", label: "Penerima" },
          { key: "template_type", label: "Template" },
          { key: "delivery_mode", label: "Mode" },
          { key: "status", label: "Status", status: true },
          { key: "blocked_reason", label: "Alasan terblokir" },
          { key: "created_at", label: "Dibuat" }
        ]}
      />
      <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">
        Token reset dan invite mentah tidak disimpan di event ini. Token manual-copy hanya ditampilkan satu kali di mode local/friendly-pilot.
      </div>
    </section>
  );
}
