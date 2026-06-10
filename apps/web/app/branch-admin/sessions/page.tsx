import { getBranchSessions } from "../../../lib/api";
import { DataTable } from "../../../components/DataTable";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function BranchAdminSessionsPage() {
  const payload = await getBranchSessions();
  return (
    <section>
      <PageHeader title="Session Cabang" description="Fondasi kontrol session aktif. Force logout adalah aksi API yang diaudit dan tidak memengaruhi pesan klien." blockedReason={payload.blockedReason} />
      <DataTable rows={payload.data} columns={[{ key: "user_id", label: "User" }, { key: "status", label: "Status", status: true }, { key: "last_seen_at", label: "Terakhir aktif" }, { key: "user_agent", label: "User Agent" }]} />
    </section>
  );
}
