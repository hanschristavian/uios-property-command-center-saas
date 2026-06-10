"use client";

import { useState } from "react";
import { getCsrfToken, logoutWithCookie } from "../lib/api";

export function LogoutPanel() {
  const [state, setState] = useState("Logout mencabut session di server.");

  async function logout() {
    setState("Menyiapkan token CSRF...");
    const csrf = await getCsrfToken();
    if (csrf.blocked || !csrf.data.csrf_token) {
      setState(`Diblokir: ${csrf.blockedReason || "csrf_unavailable"}`);
      return;
    }
    const response = await logoutWithCookie(csrf.data.csrf_token);
    setState(response.blocked ? `Diblokir: ${response.blockedReason || "logout_failed"}` : "Berhasil logout. Cookie session dibersihkan.");
  }

  return (
    <div className="rounded-md border border-line bg-white p-4 shadow-panel">
      <h2 className="text-base font-semibold text-ink">Logout</h2>
      <p className="mt-2 text-sm text-graphite">Ini hanya kontrol session. Tidak memengaruhi WABA, draft, approval, atau pesan klien.</p>
      <button type="button" onClick={logout} className="mt-4 rounded-md border border-danger bg-danger px-3 py-2 text-xs font-semibold text-white">
        Logout
      </button>
      <div className="mt-3 text-sm text-graphite">{state}</div>
    </div>
  );
}
