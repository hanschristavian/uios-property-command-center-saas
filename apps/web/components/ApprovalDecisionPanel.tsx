"use client";

import { useState } from "react";
import { postJson } from "../lib/api";

export function ApprovalDecisionPanel({ approvalId }: { approvalId?: string }) {
  const [state, setState] = useState("Persetujuan hanya mengubah status draft. Tidak pernah mengirim pesan keluar.");

  async function decide(decision: "approve" | "reject") {
    if (!approvalId) {
      setState("Diblokir: belum ada approval yang dipilih.");
      return;
    }
    const response = await postJson<{ data?: { status?: string; send_blocked_reason?: string }; blocked?: boolean; blockedReason?: string }>(
      `/approvals/${approvalId}/${decision}`,
      decision === "reject" ? { reason: "Ditolak saat review demo" } : {},
      {}
    );
    if (response.blocked) {
      setState(`Diblokir: ${response.blockedReason || "approval_decision_failed"}`);
      return;
    }
    setState(`${response.data?.status || decision.toUpperCase()} · ${response.data?.send_blocked_reason || "pengiriman keluar tetap nonaktif"}`);
  }

  return (
    <div className="rounded-md border border-line bg-white p-4 shadow-panel">
      <h2 className="text-base font-semibold text-ink">Keputusan Manusia</h2>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" onClick={() => decide("approve")} className="rounded-md border border-teal bg-teal px-3 py-2 text-xs font-semibold text-white">
          Setujui Draft
        </button>
        <button type="button" onClick={() => decide("reject")} className="rounded-md border border-danger bg-danger px-3 py-2 text-xs font-semibold text-white">
          Tolak Draft
        </button>
        <button disabled title="Persetujuan bukan aksi kirim pesan." className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-graphite disabled:cursor-not-allowed disabled:opacity-70">
          Mode Kirim Nonaktif
        </button>
      </div>
      <div className="mt-3 text-sm text-graphite">{state}</div>
    </div>
  );
}
