import { DetailPanel } from "../../../components/DetailPanel";
import { PageHeader } from "../../../components/PageHeader";
import { getCurrentSession } from "../../../lib/api";

export default async function AccountSessionPage() {
  const payload = await getCurrentSession();
  const data = payload.data || {};
  const session = (data.session || {}) as Record<string, unknown>;
  const user = (data.user || {}) as Record<string, unknown>;

  return (
    <div className="grid gap-5">
      <PageHeader title="Sesi Akun" description="Sesi login saat ini. Token sesi disimpan sebagai hash dan tidak ditampilkan." blockedReason={payload.blockedReason} />
      <DetailPanel
        title="Sesi Saat Ini"
        status={String(session.status || "BLOCKED")}
        rows={[
          { label: "User", value: user.full_name || user.email },
          { label: "Role", value: user.role_name },
          { label: "Organization", value: user.organization_id },
          { label: "Branch", value: session.branch_id || user.branch_id },
          { label: "Metode auth", value: data.auth_method || session.auth_method },
          { label: "Kedaluwarsa", value: session.expires_at },
          { label: "Terakhir aktif", value: session.last_seen_at },
          { label: "Versi session", value: session.session_version }
        ]}
      />
    </div>
  );
}
