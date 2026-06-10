import { BlockedAction } from "../../components/BlockedAction";
import { DataTable } from "../../components/DataTable";
import { DetailPanel } from "../../components/DetailPanel";
import { FilterBar } from "../../components/FilterBar";
import { PageHeader } from "../../components/PageHeader";
import { getAgents, getLeads } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function LeadsPage() {
  const [payload, agents] = await Promise.all([getLeads(), getAgents()]);
  const selected = payload.data[0];
  return (
    <section>
      <PageHeader title="Lead" description="Antrian lead dengan stage lifecycle, status owner, score, next action, dan catatan." blockedReason={payload.blockedReason} />
      <FilterBar label="Cari dan filter" fields={["Cari lead atau catatan", "Stage", "Status", "Owner"]} />
      <DataTable
        rows={payload.data as unknown as Record<string, unknown>[]}
        columns={[
          { key: "id", label: "ID" },
          { key: "lifecycle_stage", label: "Stage" },
          { key: "status", label: "Status", status: true },
          { key: "score", label: "Score" },
          { key: "next_action_at", label: "Action Berikutnya" },
          { key: "notes", label: "Catatan" }
        ]}
      />
      <div className="mt-6 grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        {selected ? (
          <DetailPanel
            title="Detail Lead"
            status={selected.status}
            action={<BlockedAction label="Kirim nonaktif" reason="Pesan outbound membutuhkan modul kirim manual di masa depan dan draft yang disetujui." />}
            rows={[
              { label: "Lifecycle", value: selected.lifecycle_stage },
              { label: "Score", value: selected.score },
              { label: "Owner", value: selected.owner_id },
              { label: "Action berikutnya", value: selected.next_action_at },
              { label: "Catatan", value: selected.notes }
            ]}
          />
        ) : (
          <DetailPanel title="Detail Lead" rows={[{ label: "Status", value: "Belum ada lead dari API" }]} />
        )}
        <DetailPanel
          title="Assignment Area"
          rows={[
            { label: "Agen terbaca", value: agents.data.length },
            { label: "Aksi status", value: "PATCH /leads/{id} dan /status tersedia lewat API" },
            { label: "Aksi catatan", value: "POST /leads/{id}/note diaudit" }
          ]}
        />
      </div>
    </section>
  );
}
