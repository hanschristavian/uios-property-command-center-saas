import { getBranchSubscription } from "../../../lib/api";
import { MetricPanel } from "../../../components/MetricPanel";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function BranchAdminSubscriptionPage() {
  const payload = await getBranchSubscription();
  const data = payload.data;
  return (
    <section>
      <PageHeader title="Subscription Cabang" description="Limit seat, seat aktif, dan status subscription untuk cabang ini." blockedReason={payload.blockedReason} />
      <div className="grid gap-4 md:grid-cols-3">
        <MetricPanel label="Limit seat agen" value={data.agent_seat_limit || 0} />
        <MetricPanel label="Seat agen aktif" value={data.active_agent_seats || 0} />
        <MetricPanel label="Seat tersedia" value={data.available_agent_seats || 0} />
      </div>
      <pre className="mt-6 overflow-auto rounded-md border border-line bg-white p-4 text-xs text-ink shadow-panel">{JSON.stringify(data.subscription || {}, null, 2)}</pre>
    </section>
  );
}
