"use client";

import { useState } from "react";
import { inviteBranchUser, revokeBranchInvite } from "../lib/api";

export function InviteUserForm() {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("AGENT");
  const [token, setToken] = useState("");
  const [inviteId, setInviteId] = useState("");
  const [status, setStatus] = useState("Undangan membuat event email auth, tetapi email live tetap nonaktif sampai provider disetujui.");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("Membuat undangan...");
    const response = await inviteBranchUser(email, role);
    if (response.blocked) {
      setStatus(`Diblokir: ${response.blockedReason || "invite_failed"}`);
      return;
    }
    const data = response.data || {};
    const invite = (data.invite || {}) as Record<string, unknown>;
    const emailStatus = typeof data.email_delivery_status === "string" ? data.email_delivery_status : "not_recorded";
    setInviteId(String(invite.id || ""));
    setToken(typeof data.dev_invite_token === "string" ? data.dev_invite_token : "");
    setStatus(`Undangan dibuat. Event email auth: ${emailStatus}. Token ditampilkan sekali untuk copy manual jika tersedia.`);
  }

  async function revoke() {
    if (!inviteId) {
      setStatus("Tidak ada ID undangan aktif untuk dicabut.");
      return;
    }
    const response = await revokeBranchInvite(inviteId);
    if (response.blocked) {
      setStatus(`Diblokir: ${response.blockedReason || "revoke_failed"}`);
      return;
    }
    setStatus("Undangan dicabut.");
  }

  return (
    <div className="grid gap-4 rounded-md border border-line bg-white p-4 shadow-panel">
      <h2 className="text-base font-semibold text-ink">Undang User</h2>
      <form onSubmit={submit} className="grid gap-3 md:grid-cols-[1fr_160px_auto]">
        <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" placeholder="agent@example.com" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        <select value={role} onChange={(event) => setRole(event.target.value)} className="h-10 rounded-md border border-line bg-mist px-3 text-sm">
          <option value="AGENT">AGENT</option>
          <option value="BRANCH_MANAGER">BRANCH_MANAGER</option>
          <option value="VIEWER">VIEWER</option>
          <option value="IMPLEMENTATION_CONSULTANT">IMPLEMENTATION_CONSULTANT</option>
        </select>
        <button type="submit" className="rounded-md border border-teal bg-teal px-4 py-2 text-sm font-semibold text-white">Buat Undangan</button>
      </form>
      {token ? (
        <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">
          <div className="font-semibold">Ditampilkan sekali saja</div>
          <div className="mt-2 break-all font-mono text-xs">{token}</div>
        </div>
      ) : null}
      <div className="flex flex-wrap items-center gap-3 text-sm text-graphite">
        <span>{status}</span>
        <button type="button" onClick={revoke} disabled={!inviteId} className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold disabled:cursor-not-allowed disabled:opacity-60">Cabut Undangan Ini</button>
      </div>
    </div>
  );
}
