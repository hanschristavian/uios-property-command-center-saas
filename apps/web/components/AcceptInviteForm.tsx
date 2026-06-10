"use client";

import { useState } from "react";
import { acceptInvite } from "../lib/api";

export function AcceptInviteForm({ initialToken = "" }: { initialToken?: string }) {
  const [token, setToken] = useState(initialToken);
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState("Tempel token undangan dari admin cabang.");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("Menerima undangan...");
    const response = await acceptInvite(token, password, fullName);
    if (response.blocked) {
      setStatus(`Diblokir: ${response.blockedReason || "invite_accept_failed"}`);
      return;
    }
    setStatus("Undangan diterima. Password akun sudah dibuat; masuk dari halaman Masuk.");
  }

  return (
    <form onSubmit={submit} className="max-w-xl rounded-md border border-line bg-white p-5 shadow-panel">
      <div className="grid gap-3">
        <label className="grid gap-1 text-sm font-medium text-ink">
          Token Undangan
          <textarea value={token} onChange={(event) => setToken(event.target.value)} rows={3} className="rounded-md border border-line bg-mist px-3 py-2 text-sm" />
        </label>
        <label className="grid gap-1 text-sm font-medium text-ink">
          Nama Lengkap
          <input value={fullName} onChange={(event) => setFullName(event.target.value)} className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        </label>
        <label className="grid gap-1 text-sm font-medium text-ink">
          Password
          <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        </label>
        <button type="submit" className="rounded-md border border-teal bg-teal px-4 py-2 text-sm font-semibold text-white">Terima Undangan</button>
        <div className="text-sm text-graphite">{status}</div>
      </div>
    </form>
  );
}
