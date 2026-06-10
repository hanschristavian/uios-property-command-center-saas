"use client";

import { useState } from "react";
import { getAgentActions, postAgentAction } from "../lib/api";
import type { AgentAction, AgentActionsPayload } from "../lib/types";
import { StatusBadge } from "./StatusBadge";

function whySummary(action: AgentAction): string {
  const why = action.why_am_i_seeing_this || {};
  const trigger = typeof why.trigger === "string" ? why.trigger : "";
  const next = typeof why.next_action_at === "string" ? why.next_action_at : "";
  const preview = typeof why.latest_inbound_preview === "string" ? why.latest_inbound_preview : "";
  return trigger || preview || next || "Sistem menandai item ini perlu ditindaklanjuti.";
}

export function AgentActionQueue({ initialPayload, blockedReason }: { initialPayload: AgentActionsPayload; blockedReason?: string }) {
  const [payload, setPayload] = useState<AgentActionsPayload>(initialPayload);
  const [state, setState] = useState<Record<string, string>>({});
  const [offline, setOffline] = useState<string | undefined>(blockedReason);
  const actions = payload.actions || [];
  const summary = payload.summary || {};

  async function run(action: AgentAction, command: "done" | "snooze" | "nurture" | "suppress", days?: number) {
    const id = action.action_id;
    setState((current) => ({ ...current, [id]: "running" }));
    const response = await postAgentAction(id, command, days ? { days } : {});
    if (response.blocked) {
      setState((current) => ({ ...current, [id]: response.blockedReason || "api_blocked" }));
      return;
    }
    const refreshed = await getAgentActions();
    if (refreshed.blocked) {
      setOffline(refreshed.blockedReason || "api_unavailable");
      setState((current) => ({ ...current, [id]: "blocked_refresh_failed" }));
      return;
    }
    setPayload(refreshed.data);
    setState((current) => ({ ...current, [id]: "done" }));
    setOffline(undefined);
  }

  return (
    <section className="rounded-md border border-line bg-white p-4 shadow-panel">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-ink">Antrian Aksi Agen</h2>
          <p className="mt-1 text-xs font-medium text-graphite">Hanya draft dan review — kontrol ini tidak mengirim pesan ke klien.</p>
        </div>
        <div className="text-right text-xs text-graphite">
          <div>{summary.count || actions.length} jatuh tempo</div>
          <div>{summary.overdue || 0} terlambat · {summary.waba_needs_reply || 0} WABA</div>
        </div>
      </div>
      {offline ? <div className="mt-3 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-950">Tidak tersedia / offline: {offline}</div> : null}
      <div className="mt-4 grid gap-3">
        {actions.length === 0 ? <div className="rounded-md border border-line bg-mist p-4 text-sm text-graphite">Tidak ada tindakan jatuh tempo dari API.</div> : null}
        {actions.map((action) => {
          const blocked = (action.blocked_reasons || []).length > 0;
          const blockedText = (action.blocked_reasons || []).join(", ");
          const running = state[action.action_id] === "running";
          return (
            <article key={action.action_id} className="rounded-md border border-line p-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge value={action.state || action.action_type || "DUE"} />
                    <span className="text-sm font-semibold text-ink">{action.display_name || action.title || action.entity_id}</span>
                  </div>
                  <div className="mt-2 text-xs text-graphite">
                    {action.action_type || "action"} · {action.entity_type || "entity"} · prioritas {action.priority_sort ?? "-"}
                  </div>
                  <div className="mt-2 text-sm text-ink">{whySummary(action)}</div>
                  <div className="mt-2 text-xs text-graphite">Jatuh tempo: {action.due_at || action.next_action_at || "-"}</div>
                  {action.branch_id ? <div className="mt-1 text-xs text-graphite">Cabang: {action.branch_id}</div> : null}
                  {blocked ? <div className="mt-2 text-xs font-semibold text-red-700">Diblokir: {blockedText}</div> : null}
                  {state[action.action_id] && state[action.action_id] !== "running" ? <div className="mt-2 text-xs text-graphite">Aksi terakhir: {state[action.action_id]}</div> : null}
                </div>
                <div className="flex flex-wrap gap-2">
                  <button type="button" disabled={blocked || running} onClick={() => run(action, "done")} title={blockedText || "Tandai sudah ditinjau/selesai"} className="rounded-md border border-teal bg-teal px-3 py-2 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">Selesai</button>
                  <button type="button" disabled={blocked || running} onClick={() => run(action, "snooze", 7)} title={blockedText || "Sembunyikan selama 7 hari"} className="rounded-md border border-line bg-white px-3 py-2 text-xs font-semibold text-ink disabled:cursor-not-allowed disabled:opacity-50">Tunda 7 hari</button>
                  <button type="button" disabled={blocked || running} onClick={() => run(action, "snooze", 30)} title={blockedText || "Sembunyikan selama 30 hari"} className="rounded-md border border-line bg-white px-3 py-2 text-xs font-semibold text-ink disabled:cursor-not-allowed disabled:opacity-50">Tunda 30 hari</button>
                  <button type="button" disabled={blocked || running} onClick={() => run(action, "nurture")} title={blockedText || "Pindahkan ke follow-up 90 hari"} className="rounded-md border border-line bg-white px-3 py-2 text-xs font-semibold text-ink disabled:cursor-not-allowed disabled:opacity-50">Follow-up 90 hari</button>
                  <button type="button" disabled={blocked || running} onClick={() => run(action, "suppress")} title={blockedText || "Sembunyikan tindakan ini"} className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-graphite disabled:cursor-not-allowed disabled:opacity-50">Sembunyikan</button>
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
