import { getSuperAdminUsage } from "../../../lib/api";
import { MetricPanel } from "../../../components/MetricPanel";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function SuperAdminUsagePage() {
  const payload = await getSuperAdminUsage();
  return (
    <section>
      <PageHeader title="Usage Platform" description="Snapshot usage komersial KAIROS lintas organization, cabang, dan seat agen yang terpasang." blockedReason={payload.blockedReason} />
      <div className="grid gap-4 md:grid-cols-3">
        <MetricPanel label="Organization" value={String(payload.data.organizations || 0)} />
        <MetricPanel label="Cabang" value={String(payload.data.branches || 0)} />
        <MetricPanel label="Seat agen aktif" value={String(payload.data.active_agent_seats || 0)} />
      </div>
    </section>
  );
}
