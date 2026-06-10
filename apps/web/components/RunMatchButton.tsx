"use client";

import { useState } from "react";
import { postJson } from "../lib/api";

export function RunMatchButton({ buyerRequestId }: { buyerRequestId?: string }) {
  const [state, setState] = useState<"idle" | "running" | "done" | "blocked">("idle");
  const [detail, setDetail] = useState<string>("Matching deterministik saja. Tidak ada AI atau aksi outbound.");

  async function runMatch() {
    if (!buyerRequestId) {
      setState("blocked");
      setDetail("Pilih permintaan buyer sebelum menjalankan matching.");
      return;
    }
    setState("running");
    const result = await postJson<{ data?: unknown[]; blocked?: boolean; blockedReason?: string }>("/matches/run", { buyer_request_id: buyerRequestId }, { data: [] });
    if (result.blocked) {
      setState("blocked");
      setDetail(result.blockedReason || "api_unavailable");
      return;
    }
    setState("done");
    setDetail(`${result.data?.length || 0} kandidat match tersimpan.`);
  }

  return (
    <div className="flex flex-col items-start gap-2">
      <button
        type="button"
        onClick={runMatch}
        disabled={state === "running"}
        className="rounded-md border border-teal bg-teal px-3 py-2 text-xs font-semibold text-white disabled:cursor-wait disabled:opacity-70"
      >
        {state === "running" ? "Memproses..." : "Jalankan Match"}
      </button>
      <div className="text-xs text-graphite">{detail}</div>
    </div>
  );
}
