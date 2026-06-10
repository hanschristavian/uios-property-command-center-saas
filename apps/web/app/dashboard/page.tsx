import { getAgentActions, getAgentDashboard, getTasks } from "../../lib/api";
import { AgentActionQueue } from "../../components/AgentActionQueue";
import { DataTable } from "../../components/DataTable";
import { MetricPanel } from "../../components/MetricPanel";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";

export const dynamic = "force-dynamic";

function displayLeadStage(stage: string): string {
  const labels: Record<string, string> = {
    NEW: "Baru",
    QUALIFYING: "Kualifikasi",
    SURVEY: "Survei",
    NEGOTIATION: "Negosiasi",
    CLOSED: "Selesai",
    WON: "Menang",
    LOST: "Gagal",
    CLOSED_WON: "Menang",
    CLOSED_LOST: "Gagal"
  };
  return labels[stage] || stage;
}

function displayBlockedItem(item: string): string {
  if (item === "WABA outbound disabled in MVP") return "Pengiriman WABA dinonaktifkan di MVP.";
  return item;
}

function displayWorkflowLabel(value: unknown): string {
  const raw = String(value || "");
  const labels: Record<string, string> = {
    "Import/backfill": "Impor / backfill",
    "Search/match": "Pencarian / matching",
    "Agent actions": "Aksi agen",
    Outbound: "Pengiriman pesan"
  };
  return labels[raw] || raw;
}

function displayWorkflowStatus(value: unknown): string {
  const raw = String(value || "");
  const labels: Record<string, string> = {
    SUPERVISED_ONLY: "Diawasi",
    DETERMINISTIC: "Deterministik",
    AUDITED_MANUAL: "Manual, diaudit",
    DISABLED: "Nonaktif"
  };
  return labels[raw] || raw;
}

function displayWorkflowDetail(value: unknown): string {
  const raw = String(value || "");
  const exact: Record<string, string> = {
    "Draft and approval only": "Hanya draft dan persetujuan"
  };
  if (exact[raw]) return exact[raw];
  const warningRows = raw.match(/^(\d+) warning rows$/);
  if (warningRows) return `${warningRows[1]} baris peringatan`;
  const candidateMatches = raw.match(/^(\d+) candidate matches$/);
  if (candidateMatches) return `${candidateMatches[1]} kandidat match`;
  const overdueFollowups = raw.match(/^(\d+) overdue follow-ups$/);
  if (overdueFollowups) return `${overdueFollowups[1]} follow-up terlambat`;
  return raw;
}

export default async function DashboardPage() {
  const [payload, tasks, actions] = await Promise.all([getAgentDashboard(), getTasks(), getAgentActions()]);
  const data = payload.data;
  const stages = data.leads_by_stage || {};
  const statuses = data.leads_by_status || {};
  const leakage = data.leakage_summary || {};
  const workflowRows = ((data.operator_workflow_status || []) as Record<string, unknown>[]).map((row) => ({
    ...row,
    workflow: displayWorkflowLabel(row.workflow),
    status: displayWorkflowStatus(row.status),
    detail: displayWorkflowDetail(row.detail)
  }));
  const leakageRows = [
    { queue: "Lead tanpa PIC", count: leakage.unowned_leads_count || 0, next_step: "Tentukan PIC" },
    { queue: "Lead mandek", count: leakage.stale_leads_count || 0, next_step: "Tentukan aksi berikutnya" },
    { queue: "Follow-up terlambat", count: leakage.overdue_followups_count || 0, next_step: "Tinjau antrian" },
    { queue: "WABA perlu dibalas", count: leakage.waba_needs_reply_count || 0, next_step: "Buat draft / tinjau" },
    { queue: "Peringatan Impor", count: leakage.import_warnings_count || 0, next_step: "Tinjau bukti" }
  ];
  return (
    <section>
      <PageHeader title="Aktivitas Agen Hari Ini" description="Ringkasan kerja harian untuk lead, balasan WABA, tugas survei, dan item yang perlu ditinjau." blockedReason={payload.blockedReason} />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricPanel label="Tahap Lead" value={Object.values(stages).reduce((sum, value) => sum + value, 0)} detail={Object.keys(stages).map(displayLeadStage).join(", ") || "Tidak ada data API"} />
        <MetricPanel label="Follow-up terlambat" value={data.overdue_followups?.length || 0} detail="Perlu aksi operator eksplisit" />
        <MetricPanel label="Survei hari ini" value={data.surveys_today?.length || 0} detail="Hanya tugas survei" />
        <MetricPanel label="Menunggu Persetujuan" value={data.pending_approvals || 0} detail="Persetujuan tidak mengirim pesan" />
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricPanel label="Cakupan Cabang" value={data.branch_id ? "Cabang" : "Organisasi"} detail={data.branch_id || "Semua cabang dalam organisasi"} />
        <MetricPanel label="Aksi jatuh tempo" value={actions.data.summary?.count || 0} detail={`${actions.data.summary?.overdue || 0} terlambat`} />
        <MetricPanel label="Peringatan Impor" value={leakage.import_warnings_count || 0} detail="Backfill diawasi" />
        <MetricPanel label="Mode Pengiriman Pesan" value="Nonaktif" detail="Hanya draft & persetujuan" />
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        <div className="rounded-md border border-line bg-white p-4 shadow-panel">
          <h2 className="text-base font-semibold text-ink">Prioritas Lead</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {["HOT", "WARM", "COLD"].map((status) => (
              <div key={status} className="rounded-md border border-line p-3">
                <StatusBadge value={status} />
                <div className="mt-3 text-2xl font-semibold text-ink">{statuses[status] || 0}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-md border border-amber-200 bg-amber-50 p-4 shadow-panel">
          <h2 className="text-base font-semibold text-amber-950">Item yang Diblokir</h2>
          <ul className="mt-3 space-y-2 text-sm text-amber-950">
            {(data.blocked_items || ["API tidak tersedia"]).map((item) => (
              <li key={item} className="flex items-center gap-2">
                <span className="status-dot bg-amber" />
                {displayBlockedItem(String(item))}
              </li>
            ))}
          </ul>
        </div>
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-[0.95fr_1.05fr]">
        <DataTable
          rows={leakageRows}
          columns={[
            { key: "queue", label: "Antrian Operator" },
            { key: "count", label: "Jumlah" },
            { key: "next_step", label: "Langkah berikutnya" }
          ]}
        />
        <DataTable
          rows={workflowRows}
          columns={[
            { key: "workflow", label: "Workflow" },
            { key: "status", label: "Status" },
            { key: "detail", label: "Detail" }
          ]}
        />
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        <AgentActionQueue initialPayload={actions.data} blockedReason={actions.blockedReason} />
        <DataTable
          rows={(data.latest_waba_inbound || []) as Record<string, unknown>[]}
          columns={[
            { key: "body", label: "Pesan WABA terbaru" },
            { key: "status", label: "Status", status: true },
            { key: "created_at", label: "Diterima" }
          ]}
        />
      </div>
      <div className="mt-6">
        <DataTable
          rows={tasks.data as unknown as Record<string, unknown>[]}
          columns={[
            { key: "title", label: "Tugas" },
            { key: "task_type", label: "Tipe" },
            { key: "status", label: "Status", status: true },
            { key: "due_at", label: "Jatuh Tempo" }
          ]}
        />
      </div>
    </section>
  );
}
