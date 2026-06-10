import { getSuperAdminSubscriptions } from "../../../lib/api";
import { DataTable } from "../../../components/DataTable";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function SuperAdminSubscriptionsPage() {
  const payload = await getSuperAdminSubscriptions();
  return (
    <section>
      <PageHeader title="Subscription" description="Ringkasan plan, cabang, dan limit seat. Perubahan limit seat harus diaudit dan tidak boleh diam-diam menambah agen melebihi kapasitas." blockedReason={payload.blockedReason} />
      <DataTable rows={payload.data} columns={[{ key: "organization_id", label: "Organization" }, { key: "branch_id", label: "Cabang" }, { key: "status", label: "Status", status: true }, { key: "agent_seat_limit", label: "Seat agen" }, { key: "branch_limit", label: "Limit cabang" }]} />
    </section>
  );
}
