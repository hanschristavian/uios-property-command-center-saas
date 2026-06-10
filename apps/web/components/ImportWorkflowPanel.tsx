"use client";

import { useState } from "react";
import { postJson } from "../lib/api";

const sampleRows = {
  listings: [{ title: "Listing Demo Impor", area: "Mulyosari", price: 1250000000, property_type: "house", status: "ACTIVE" }],
  "buyer-requests": [{ preferred_area: "Mulyosari", budget_min: 900000000, budget_max: 1500000000, property_type: "house", status: "OPEN" }],
  leads: [{ display_name: "Lead Demo Impor", phone: "0812-9000-0000", status: "WARM" }],
  "sold-comps": [{ area: "Mulyosari", sold_price: 1100000000, property_type: "house", confidence: "MANUAL" }]
} as const;

export function ImportWorkflowPanel() {
  const [importType, setImportType] = useState<keyof typeof sampleRows>("listings");
  const [jobId, setJobId] = useState<string | undefined>();
  const [state, setState] = useState("Preview hanya menulis bukti import. Commit memakai job preview tersebut.");

  async function preview() {
    const response = await postJson<{ data?: { import_job?: { id?: string }; summary?: Record<string, unknown> }; blocked?: boolean; blockedReason?: string }>(
      `/imports/${importType}/preview`,
      { source_type: "SUPERVISED_JSON", rows: sampleRows[importType] as unknown as Record<string, unknown>[] },
      {}
    );
    if (response.blocked || !response.data?.import_job?.id) {
      setState(`Diblokir: ${response.blockedReason || "preview_failed"}`);
      return;
    }
    setJobId(response.data.import_job.id);
    setState(`Preview siap: ${JSON.stringify(response.data.summary)}`);
  }

  async function commit() {
    if (!jobId) {
      setState("Diblokir: job preview wajib ada sebelum commit.");
      return;
    }
    const response = await postJson<{ data?: { summary?: Record<string, unknown> }; blocked?: boolean; blockedReason?: string }>(
      `/imports/${importType}/commit`,
      { import_job_id: jobId },
      {}
    );
    setState(response.blocked ? `Diblokir: ${response.blockedReason || "commit_failed"}` : `Hasil commit: ${JSON.stringify(response.data?.summary)}`);
  }

  return (
    <div className="rounded-md border border-line bg-white p-4 shadow-panel">
      <h2 className="text-base font-semibold text-ink">Impor Terawasi</h2>
      <div className="mt-3 flex flex-wrap gap-2">
        <select value={importType} onChange={(event) => setImportType(event.target.value as keyof typeof sampleRows)} className="h-9 rounded-md border border-line bg-mist px-3 text-sm text-ink">
          <option value="listings">Listing</option>
          <option value="buyer-requests">Permintaan Pembeli/Penyewa</option>
          <option value="leads">Lead</option>
          <option value="sold-comps">Sold Comps</option>
        </select>
        <button type="button" onClick={preview} className="rounded-md border border-teal bg-teal px-3 py-2 text-xs font-semibold text-white">
          Preview
        </button>
        <button type="button" onClick={commit} className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-ink">
          Commit Row Valid
        </button>
      </div>
      <div className="mt-3 text-sm text-graphite">{state}</div>
    </div>
  );
}
