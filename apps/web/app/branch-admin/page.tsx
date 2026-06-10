import { getBranchPerformance, getBranchRouting, getBranchSessions, getBranchSubscription, getBranchWabaConfigs } from "../../lib/api";
import { DataTable } from "../../components/DataTable";
import { MetricPanel } from "../../components/MetricPanel";
import { PageHeader } from "../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function BranchAdminPage() {
  const [subscription, waba, routing, sessions, performance] = await Promise.all([
    getBranchSubscription(),
    getBranchWabaConfigs(),
    getBranchRouting(),
    getBranchSessions(),
    getBranchPerformance()
  ]);
  const sub = subscription.data;
  const perf = performance.data;
  return (
    <section>
      <PageHeader title="Admin Cabang" description="Halaman owner cabang untuk user, seat, konfigurasi WABA receive-only, routing, session, dan kesehatan workload." blockedReason={subscription.blockedReason || waba.blockedReason} />
      <div className="grid gap-4 md:grid-cols-4">
        <MetricPanel label="Batas seat" value={sub.agent_seat_limit || 0} detail="Kapasitas agen sesuai langganan" />
        <MetricPanel label="Seat aktif" value={sub.active_agent_seats || 0} detail={`${sub.available_agent_seats || 0} tersedia`} />
        <MetricPanel label="Konfig WABA" value={waba.data.length} detail="Mapping receive-only" />
        <MetricPanel label="Session aktif" value={sessions.data.length} detail="Bisa dipaksa logout lewat API" />
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        <DataTable rows={(perf.agents || []) as Record<string, unknown>[]} columns={[{ key: "agent", label: "Agen" }, { key: "leads_assigned", label: "Assigned" }, { key: "open_leads", label: "Lead Open" }]} />
        <div className="rounded-md border border-line bg-white p-4 shadow-panel">
          <h2 className="text-base font-semibold text-ink">Status Routing</h2>
          <pre className="mt-3 overflow-auto rounded-md bg-mist p-3 text-xs text-ink">{JSON.stringify(routing.data, null, 2)}</pre>
        </div>
      </div>
    </section>
  );
}
