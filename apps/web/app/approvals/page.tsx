import { ApprovalDecisionPanel } from "../../components/ApprovalDecisionPanel";
import { DataTable } from "../../components/DataTable";
import { DetailPanel } from "../../components/DetailPanel";
import { PageHeader } from "../../components/PageHeader";
import { getApprovals } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function ApprovalsPage() {
  const payload = await getApprovals();
  const selected = payload.data.find((approval) => approval.status === "WAITING_APPROVAL") || payload.data[0];
  return (
    <section>
      <PageHeader title="Persetujuan" description="Draft pesan dan aksi operator yang menunggu approval manusia. Approval tidak berarti mengirim pesan di MVP." blockedReason={payload.blockedReason} />
      <DataTable
        rows={payload.data}
        columns={[
          { key: "id", label: "Approval" },
          { key: "entity_type", label: "Entitas" },
          { key: "entity_id", label: "Entity ID" },
          { key: "status", label: "Status", status: true }
        ]}
      />
      <div className="mt-6 grid gap-4 xl:grid-cols-[1fr_0.8fr]">
        <DetailPanel
          title="Detail Approval"
          status={selected?.status}
          rows={[
            { label: "Approval", value: selected?.id },
            { label: "Entitas", value: selected?.entity_type },
            { label: "Entity ID", value: selected?.entity_id },
            { label: "Alasan keputusan", value: selected?.decision_reason }
          ]}
        />
        <ApprovalDecisionPanel approvalId={selected?.id} />
      </div>
    </section>
  );
}
