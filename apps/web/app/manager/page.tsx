import { DataTable } from "../../components/DataTable";
import { MetricPanel } from "../../components/MetricPanel";
import { PageHeader } from "../../components/PageHeader";
import { getAgentActions, getAgentAnalytics, getBranchAnalytics } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function ManagerPage() {
  const [branchPayload, agentsPayload, actionsPayload] = await Promise.all([getBranchAnalytics(), getAgentAnalytics(), getAgentActions()]);
  const data = branchPayload.data;
  const agents = agentsPayload.data.agents || [];
  const actionSummary = actionsPayload.data.summary || {};
  const blockedReason = branchPayload.blockedReason || agentsPayload.blockedReason || actionsPayload.blockedReason;
  return (
    <section>
      <PageHeader title="Manajer Cabang" description="Pantauan kebocoran revenue dari follow-up lead, backlog review WABA, beban survei, dan workload agen." blockedReason={blockedReason} />
      <div className="mb-4 rounded-md border border-line bg-white p-3 shadow-panel">
        <div className="text-xs font-semibold uppercase text-graphite">Konteks Cabang</div>
        <select disabled className="mt-2 h-9 rounded-md border border-line bg-mist px-3 text-sm text-graphite" title="Pilihan cabang saat ini mengikuti dev header X-Branch-Id.">
          <option>{data.branch_id || "Semua cabang dalam organisasi"}</option>
        </select>
      </div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricPanel label="Follow-up terlambat" value={data.overdue_followups || 0} />
        <MetricPanel label="Tugas survei" value={data.survey_tasks || 0} />
        <MetricPanel label="Peluang matching" value={data.match_opportunities || 0} />
        <MetricPanel label="WABA perlu dibalas" value={data.waba_needs_reply || 0} />
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricPanel label="Persetujuan menunggu" value={data.approvals_pending || 0} />
        <MetricPanel label="Sinyal radar deal" value={Object.values(data.deal_radar_counts || {}).reduce((sum, value) => sum + value, 0)} />
        <MetricPanel label="Peringatan Impor" value={(data.import_quality || {}).WARNING || 0} />
        <MetricPanel label="Tahap Lead" value={Object.values(data.leads_by_stage || {}).reduce((sum, value) => sum + value, 0)} detail={Object.keys(data.leads_by_stage || {}).join(", ") || "Belum ada pipeline"} />
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricPanel label="Action jatuh tempo" value={actionSummary.count || 0} detail="Antrian kerja agen" />
        <MetricPanel label="Action ditangani tersembunyi" value={actionSummary.suppressed_hidden || 0} detail="Selesai/ditunda/nurture/disembunyikan" />
        <MetricPanel label="Action terlambat" value={actionSummary.overdue || 0} />
        <MetricPanel label="Review WABA" value={actionSummary.waba_needs_reply || 0} detail="Hanya draft dan review" />
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        <div className="rounded-md border border-line bg-white p-4 shadow-panel">
          <h2 className="text-base font-semibold text-ink">Workload Agen</h2>
          <div className="mt-3 space-y-2">
            {agents.length === 0 ? <div className="text-sm text-graphite">Belum ada agen dari endpoint analytics.</div> : null}
            {agents.map((agent) => (
              <div key={agent.agent_id} className="flex items-center justify-between border-b border-line py-2 text-sm last:border-0">
                <span>{agent.agent}</span>
                <span className="font-semibold">{agent.open_tasks} task · {agent.owned_leads} lead</span>
              </div>
            ))}
          </div>
        </div>
        <DataTable
          rows={[
            { metric: "Follow-up terlambat", value: data.overdue_followups || 0 },
            { metric: "Tugas survei", value: data.survey_tasks || 0 },
            { metric: "Persetujuan menunggu", value: data.approvals_pending || 0 },
            { metric: "WABA perlu dibalas", value: data.waba_needs_reply || 0 },
            { metric: "Peluang matching", value: data.match_opportunities || 0 }
          ]}
          columns={[
            { key: "metric", label: "Metrik" },
            { key: "value", label: "Nilai" }
          ]}
        />
        <div className="rounded-md border border-line bg-white p-4 shadow-panel">
          <h2 className="text-base font-semibold text-ink">Item Terblokir</h2>
          <ul className="mt-3 space-y-2 text-sm text-graphite">
            {(data.blocked_items || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
