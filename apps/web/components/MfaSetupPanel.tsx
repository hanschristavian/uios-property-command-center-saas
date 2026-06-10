"use client";

import { useEffect, useState } from "react";
import { confirmMfaSetup, disableMfa, getMfaStatus, startMfaSetup } from "../lib/api";

type MfaStatus = {
  status?: string;
  required?: boolean;
  enabled_at?: string | null;
  last_verified_at?: string | null;
  recovery_codes_remaining?: number;
};

export function MfaSetupPanel() {
  const [status, setStatus] = useState<MfaStatus>({});
  const [setupSecret, setSetupSecret] = useState("");
  const [setupUri, setSetupUri] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [disableCode, setDisableCode] = useState("");
  const [disableRecoveryCode, setDisableRecoveryCode] = useState("");
  const [recoveryCodes, setRecoveryCodes] = useState<string[]>([]);
  const [message, setMessage] = useState("MFA authenticator berjalan local-first. Recovery code ditampilkan sekali.");

  async function refreshStatus() {
    const response = await getMfaStatus();
    if (response.blocked) {
      setMessage(`Diblokir: ${response.blockedReason || "mfa_status_unavailable"}`);
      return;
    }
    setStatus((response.data || {}) as MfaStatus);
  }

  useEffect(() => {
    void refreshStatus();
  }, []);

  async function beginSetup() {
    setMessage("Memulai setup MFA...");
    const response = await startMfaSetup();
    if (response.blocked) {
      setMessage(`Diblokir: ${response.blockedReason || "mfa_setup_start_failed"}`);
      return;
    }
    const data = response.data || {};
    setSetupSecret(typeof data.secret === "string" ? data.secret : "");
    setSetupUri(typeof data.otpauth_uri === "string" ? data.otpauth_uri : "");
    setRecoveryCodes([]);
    setMessage("Secret dibuat. Tambahkan ke aplikasi authenticator, lalu konfirmasi dengan kode 6 digit.");
    await refreshStatus();
  }

  async function confirmSetup(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("Mengonfirmasi setup MFA...");
    const response = await confirmMfaSetup(totpCode);
    if (response.blocked) {
      setMessage(`Diblokir: ${response.blockedReason || "mfa_setup_confirm_failed"}`);
      return;
    }
    const codes = Array.isArray(response.data?.recovery_codes) ? response.data.recovery_codes.map(String) : [];
    setRecoveryCodes(codes);
    setSetupSecret("");
    setSetupUri("");
    setTotpCode("");
    setMessage("MFA aktif. Simpan recovery code sekarang; kode hanya ditampilkan sekali.");
    await refreshStatus();
  }

  async function submitDisable(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("Menonaktifkan MFA...");
    const response = await disableMfa(disableCode, disableRecoveryCode);
    if (response.blocked) {
      setMessage(`Diblokir: ${response.blockedReason || "mfa_disable_failed"}`);
      return;
    }
    setDisableCode("");
    setDisableRecoveryCode("");
    setRecoveryCodes([]);
    setMessage("MFA dinonaktifkan. Aksi ini diaudit dan hanya sebaiknya dipakai saat recovery akun.");
    await refreshStatus();
  }

  return (
    <div className="rounded-md border border-line bg-white p-4 shadow-panel">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-ink">MFA Authenticator</h2>
          <p className="mt-1 text-sm text-graphite">Tantangan login TOTP dengan recovery code sekali pakai. SMS atau email OTP belum dikonfigurasi di pilot ini.</p>
        </div>
        <div className="rounded-md border border-line bg-mist px-3 py-2 text-sm font-semibold text-ink">{status.status || "UNKNOWN"}</div>
      </div>

      <div className="mt-4 grid gap-3 text-sm text-graphite md:grid-cols-3">
        <div>Wajib: {status.required ? "Ya" : "Tidak"}</div>
        <div>Recovery code: {status.recovery_codes_remaining ?? 0}</div>
        <div>Verifikasi terakhir: {status.last_verified_at || "Belum pernah"}</div>
      </div>

      <div className="mt-4 rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">{message}</div>

      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <div className="rounded-md border border-line p-4">
          <h3 className="text-sm font-semibold text-ink">Aktifkan MFA</h3>
          <button type="button" onClick={beginSetup} className="mt-3 rounded-md border border-teal bg-teal px-4 py-2 text-sm font-semibold text-white">
            Mulai Setup
          </button>
          {setupSecret ? (
            <form onSubmit={confirmSetup} className="mt-4 grid gap-3 border-t border-line pt-4">
              <label className="grid gap-1 text-sm font-medium text-ink">
                Secret Manual
                <textarea readOnly value={setupSecret} rows={2} className="rounded-md border border-line bg-mist px-3 py-2 text-sm" />
              </label>
              <label className="grid gap-1 text-sm font-medium text-ink">
                OTP URI
                <textarea readOnly value={setupUri} rows={3} className="rounded-md border border-line bg-mist px-3 py-2 text-xs" />
              </label>
              <label className="grid gap-1 text-sm font-medium text-ink">
                Kode 6 Digit
                <input value={totpCode} onChange={(event) => setTotpCode(event.target.value)} inputMode="numeric" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
              </label>
              <button type="submit" className="rounded-md border border-ink bg-ink px-4 py-2 text-sm font-semibold text-white">
                Konfirmasi MFA
              </button>
            </form>
          ) : null}
        </div>

        <form onSubmit={submitDisable} className="rounded-md border border-line p-4">
          <h3 className="text-sm font-semibold text-ink">Nonaktifkan MFA</h3>
          <label className="mt-3 grid gap-1 text-sm font-medium text-ink">
            Kode Authenticator
            <input value={disableCode} onChange={(event) => setDisableCode(event.target.value)} inputMode="numeric" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
          </label>
          <label className="mt-3 grid gap-1 text-sm font-medium text-ink">
            Recovery Code
            <input value={disableRecoveryCode} onChange={(event) => setDisableRecoveryCode(event.target.value)} className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
          </label>
          <button type="submit" className="mt-3 rounded-md border border-rose-700 bg-white px-4 py-2 text-sm font-semibold text-rose-700">
            Nonaktifkan MFA
          </button>
        </form>
      </div>

      {recoveryCodes.length ? (
        <div className="mt-4 rounded-md border border-line bg-mist p-4">
          <h3 className="text-sm font-semibold text-ink">Recovery Code</h3>
          <p className="mt-1 text-sm text-graphite">Ditampilkan sekali saja. Simpan sebelum meninggalkan halaman ini.</p>
          <div className="mt-3 grid gap-2 md:grid-cols-2">
            {recoveryCodes.map((code) => (
              <code key={code} className="rounded-md border border-line bg-white px-3 py-2 text-sm text-ink">
                {code}
              </code>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}
