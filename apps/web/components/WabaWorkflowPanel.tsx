"use client";

import { useState } from "react";
import { postJson } from "../lib/api";

export function WabaWorkflowPanel({ conversationId }: { conversationId?: string }) {
  const [draftId, setDraftId] = useState<string | undefined>();
  const [state, setState] = useState<string>("Workflow hanya DRAFT. Tidak ada pesan yang dikirim.");

  async function createDraft() {
    if (!conversationId) {
      setState("Diblokir: belum ada percakapan yang dipilih.");
      return;
    }
    const response = await postJson<{ data?: { id?: string; status?: string }; blocked?: boolean; blockedReason?: string }>(
      `/conversations/${conversationId}/draft-reply`,
      { body: "Terima kasih, saya cekkan opsi properti yang paling cocok dulu ya." },
      {}
    );
    if (response.blocked || !response.data?.id) {
      setState(`Diblokir: ${response.blockedReason || "draft_failed"}`);
      return;
    }
    setDraftId(response.data.id);
    setState(`Draft dibuat: ${response.data.status || "DRAFT"}`);
  }

  async function submitApproval() {
    if (!draftId) {
      setState("Diblokir: buat draft sebelum diajukan approval.");
      return;
    }
    const response = await postJson<{ data?: { approval?: { status?: string } }; blocked?: boolean; blockedReason?: string }>(
      `/message-drafts/${draftId}/submit-for-approval`,
      {},
      {}
    );
    setState(response.blocked ? `Diblokir: ${response.blockedReason || "approval_failed"}` : `Status approval: ${response.data?.approval?.status || "WAITING_APPROVAL"}`);
  }

  return (
    <div className="rounded-md border border-line bg-white p-4 shadow-panel">
      <h2 className="text-base font-semibold text-ink">Workflow Draft</h2>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" onClick={createDraft} className="rounded-md border border-teal bg-teal px-3 py-2 text-xs font-semibold text-white">
          Buat Draft
        </button>
        <button type="button" onClick={submitApproval} className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-ink">
          Ajukan Approval
        </button>
        <button disabled title="Tidak ada endpoint kirim WABA di MVP." className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-graphite disabled:cursor-not-allowed disabled:opacity-70">
          Mode Kirim Nonaktif
        </button>
      </div>
      <div className="mt-3 text-sm text-graphite">{state}</div>
    </div>
  );
}
