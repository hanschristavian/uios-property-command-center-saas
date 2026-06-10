import { DataTable } from "../../../components/DataTable";
import { InviteUserForm } from "../../../components/InviteUserForm";
import { PageHeader } from "../../../components/PageHeader";
import { getBranchInvites } from "../../../lib/api";

export const dynamic = "force-dynamic";

export default async function BranchAdminInvitesPage() {
  const payload = await getBranchInvites();
  return (
    <section>
      <PageHeader title="Undangan Cabang" description="Flow invite pilot dengan manual-copy. Token dikembalikan satu kali dan hash token mentah tidak pernah ditampilkan." blockedReason={payload.blockedReason} />
      <div className="mb-4">
        <InviteUserForm />
      </div>
      <DataTable
        rows={payload.data}
        columns={[
          { key: "email", label: "Email" },
          { key: "role_name", label: "Role" },
          { key: "status", label: "Status", status: true },
          { key: "expires_at", label: "Kedaluwarsa" },
          { key: "accepted_at", label: "Diterima" }
        ]}
      />
    </section>
  );
}
