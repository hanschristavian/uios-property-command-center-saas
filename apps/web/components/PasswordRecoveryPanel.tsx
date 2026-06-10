"use client";

import { useState } from "react";
import { confirmPasswordReset, requestPasswordReset } from "../lib/api";

export function PasswordRecoveryPanel() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [status, setStatus] = useState("Token reset manual-copy hanya ditampilkan di mode local/friendly-pilot.");

  async function requestReset(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("Menyiapkan permintaan reset...");
    const response = await requestPasswordReset(email);
    if (response.blocked) {
      setStatus(`Diblokir: ${response.blockedReason || "reset_request_failed"}`);
      return;
    }
    const data = response.data || {};
    const rawToken = typeof data.dev_reset_token === "string" ? data.dev_reset_token : "";
    const emailStatus = typeof data.email_delivery_status === "string" ? data.email_delivery_status : "not_recorded";
    if (rawToken) {
      setToken(rawToken);
      setStatus(`Token reset dibuat. Ditampilkan sekali saja. Event email auth: ${emailStatus}; tidak ada email live yang dikirim.`);
      return;
    }
    setStatus(String(data.blocked_reason || `Jika akun ada, instruksi recovery sudah disiapkan. Event email auth: ${emailStatus}.`));
  }

  async function confirmReset(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("Mengonfirmasi reset...");
    const response = await confirmPasswordReset(token, newPassword);
    if (response.blocked) {
      setStatus(`Diblokir: ${response.blockedReason || "reset_confirm_failed"}`);
      return;
    }
    setStatus("Reset password berhasil. Session yang aktif sudah dicabut.");
  }

  return (
    <div className="grid gap-4 rounded-md border border-line bg-white p-5 shadow-panel">
      <h2 className="text-base font-semibold text-ink">Recovery Password</h2>
      <form onSubmit={requestReset} className="grid gap-3">
        <label className="grid gap-1 text-sm font-medium text-ink">
          Email Akun
          <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        </label>
        <button type="submit" className="rounded-md border border-ink bg-ink px-4 py-2 text-sm font-semibold text-white">Minta Reset</button>
      </form>
      <form onSubmit={confirmReset} className="grid gap-3 border-t border-line pt-4">
        <label className="grid gap-1 text-sm font-medium text-ink">
          Token Manual
          <textarea value={token} onChange={(event) => setToken(event.target.value)} rows={3} className="rounded-md border border-line bg-mist px-3 py-2 text-sm" />
        </label>
        <label className="grid gap-1 text-sm font-medium text-ink">
          Password Baru
          <input value={newPassword} onChange={(event) => setNewPassword(event.target.value)} type="password" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        </label>
        <button type="submit" className="rounded-md border border-teal bg-teal px-4 py-2 text-sm font-semibold text-white">Konfirmasi Reset</button>
      </form>
      <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">{status}</div>
    </div>
  );
}
