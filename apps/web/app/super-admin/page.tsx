import { getSuperAdminBranches, getSuperAdminHealth, getSuperAdminOrganizations, getSuperAdminSubscriptions, getSuperAdminUsage } from "../../lib/api";
import { DataTable } from "../../components/DataTable";
import { MetricPanel } from "../../components/MetricPanel";
import { PageHeader } from "../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function SuperAdminPage() {
  const [orgs, branches, subscriptions, usage, health] = await Promise.all([
    getSuperAdminOrganizations(),
    getSuperAdminBranches(),
    getSuperAdminSubscriptions(),
    getSuperAdminUsage(),
    getSuperAdminHealth()
  ]);
  return (
    <section>
      <PageHeader title="KAIROS Super Admin" description="Control plane SaaS komersial untuk setup tenant, subscription, seat, health, dan akses support yang diaudit." blockedReason={orgs.blockedReason || usage.blockedReason} />
      <div className="grid gap-4 md:grid-cols-4">
        <MetricPanel label="Organization" value={String(usage.data.organizations || orgs.data.length)} detail="Tenant klien" />
        <MetricPanel label="Cabang" value={String(usage.data.branches || branches.data.length)} detail="Workspace cabang" />
        <MetricPanel label="Seat aktif" value={String(usage.data.active_agent_seats || 0)} detail="Seat agen terpasang" />
        <MetricPanel label="Outbound" value="Nonaktif" detail="Tidak ada endpoint kirim WABA" />
      </div>
      <div className="mt-6 rounded-md border border-line bg-white p-4 shadow-panel">
        <h2 className="text-base font-semibold text-ink">Health Tenant</h2>
        <p className="mt-2 text-sm text-graphite">Health hanya read-only di sini. Akses support membutuhkan alasan yang diaudit lewat API.</p>
        <pre className="mt-3 overflow-auto rounded-md bg-mist p-3 text-xs text-ink">{JSON.stringify(health.data, null, 2)}</pre>
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        <DataTable rows={orgs.data} columns={[{ key: "name", label: "Organization" }, { key: "slug", label: "Slug" }, { key: "status", label: "Status", status: true }]} />
        <DataTable rows={subscriptions.data} columns={[{ key: "status", label: "Subscription", status: true }, { key: "agent_seat_limit", label: "Seat" }, { key: "branch_limit", label: "Limit cabang" }]} />
      </div>
    </section>
  );
}
