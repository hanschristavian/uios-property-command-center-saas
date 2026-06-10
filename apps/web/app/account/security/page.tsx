import { PageHeader } from "../../../components/PageHeader";
import { MfaSetupPanel } from "../../../components/MfaSetupPanel";

const rows = [
  ["Cookie session", "HttpOnly, SameSite=Lax, Secure di luar local/dev/test"],
  ["CSRF", "Request cookie-auth yang mengubah data wajib memakai X-CSRF-Token"],
  ["Single session", "Masuk baru mencabut session aktif sebelumnya"],
  ["Rate limit", "Gagal login dan request reset password dicatat di auth_rate_limit_events berbasis DB"],
  ["MFA", "Fondasi authenticator TOTP dengan login challenge dan recovery code sekali pakai"],
  ["Recovery", "Reset password dan undangan user masih manual-copy token sampai email delivery dikonfigurasi"],
  ["Penyimpanan password", "Hanya hash Argon2id; password mentah tidak pernah disimpan"],
  ["Dev header", "Hanya diizinkan di mode local/dev/test"],
  ["Sisa pekerjaan", "SSO, email delivery, kebijakan rollout MFA, tuning rate limit production, dan external review masih menjadi hardening paid pilot"]
];

export default function AccountSecurityPage() {
  return (
    <div className="grid gap-5">
      <PageHeader title="Keamanan Akun" description="Status fondasi production auth untuk pilot SaaS saat ini." />
      <MfaSetupPanel />
      <div className="rounded-md border border-line bg-white p-4 shadow-panel">
        <h2 className="text-base font-semibold text-ink">Kontrol Keamanan</h2>
        <div className="mt-4 grid gap-3">
          {rows.map(([label, value]) => (
            <div key={label} className="border-t border-line pt-3">
              <div className="text-xs font-semibold uppercase text-graphite">{label}</div>
              <div className="mt-1 text-sm text-ink">{value}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
