import { getAgents, getBranchSubscription } from "../../../lib/api";
import { DataTable } from "../../../components/DataTable";
import { InviteUserForm } from "../../../components/InviteUserForm";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function BranchAdminUsersPage() {
  const [agents, subscription] = await Promise.all([getAgents(), getBranchSubscription()]);
  return (
    <section>
      <PageHeader title="User Cabang" description="Akun agen dan kapasitas seat. Tambah, disable, dan release-seat harus eksplisit dan diaudit." blockedReason={agents.blockedReason || subscription.blockedReason} />
      <div className="mb-4 rounded-md border border-line bg-white p-4 text-sm text-graphite shadow-panel">
        Kebijakan seat: {subscription.data.seat_policy || "Akun agen aktif tidak boleh melebihi seat subscription. Seat yang disabled atau released mengosongkan kapasitas."}
      </div>
      <div className="mb-4">
        <InviteUserForm />
      </div>
      <DataTable rows={agents.data as unknown as Record<string, unknown>[]} columns={[{ key: "full_name", label: "User" }, { key: "email", label: "Email" }, { key: "role_name", label: "Role" }, { key: "status", label: "Status", status: true }]} />
    </section>
  );
}
