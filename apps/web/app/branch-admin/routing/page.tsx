import { getBranchRouting } from "../../../lib/api";
import { DataTable } from "../../../components/DataTable";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function BranchAdminRoutingPage() {
  const payload = await getBranchRouting();
  const activeRule = (payload.data.active_rule || {}) as Record<string, unknown>;
  const eligible = (payload.data.eligible_agents || []) as Record<string, unknown>[];
  return (
    <section>
      <PageHeader title="Routing Lead" description="Fondasi round-robin berurutan yang menghormati seat aktif dan availability agen." blockedReason={payload.blockedReason} />
      <div className="mb-4 rounded-md border border-line bg-white p-4 shadow-panel">
        <h2 className="text-base font-semibold text-ink">Rule Aktif</h2>
        <pre className="mt-3 overflow-auto rounded-md bg-mist p-3 text-xs text-ink">{JSON.stringify(activeRule, null, 2)}</pre>
      </div>
      <DataTable rows={eligible} columns={[{ key: "full_name", label: "Agen eligible" }, { key: "availability_status", label: "Availability", status: true }, { key: "open_leads", label: "Lead terbuka" }, { key: "max_open_leads", label: "Maks terbuka" }]} />
    </section>
  );
}
