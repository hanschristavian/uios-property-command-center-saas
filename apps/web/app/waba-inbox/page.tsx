import { DataTable } from "../../components/DataTable";
import { DetailPanel } from "../../components/DetailPanel";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";
import { WabaWorkflowPanel } from "../../components/WabaWorkflowPanel";
import { getConversation, getConversations } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function WabaInboxPage() {
  const conversations = await getConversations();
  const selected = conversations.data[0];
  const detail = selected ? await getConversation(selected.id) : undefined;
  const messages = detail?.data.messages || [];
  const drafts = detail?.data.drafts || [];
  return (
    <section>
      <PageHeader title="Inbox WABA" description="Inbox receive-only. Draft bisa dibuat dan diajukan untuk approval; MVP tidak punya endpoint kirim." blockedReason={conversations.blockedReason} />
      <div className="mb-4 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-900">
        Outbound diblokir: DRAFT dan WAITING_APPROVAL adalah satu-satunya status workflow pesan di MVP ini.
      </div>
      <DataTable
        rows={conversations.data}
        columns={[
          { key: "id", label: "Conversation" },
          { key: "channel", label: "Channel" },
          { key: "status", label: "Status", status: true },
          { key: "triage_status", label: "Triage", status: true },
          { key: "last_inbound_preview", label: "Inbound Terakhir" },
          { key: "latest_message_at", label: "Pesan Terbaru" }
        ]}
      />
      <div className="mt-6 grid gap-4 xl:grid-cols-[1fr_0.8fr]">
        <DetailPanel
          title="Detail Conversation"
          status={detail?.data.triage_status || selected?.status}
          rows={[
            { label: "Conversation", value: selected?.id },
            { label: "Pesan inbound", value: messages.length },
            { label: "Drafts", value: drafts.length },
            { label: "Channel", value: selected?.channel || "WABA" }
          ]}
        >
          <div className="space-y-2">
            {messages.map((message) => (
              <div key={message.id} className="rounded-md border border-line bg-mist p-3 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-ink">{message.direction}</span>
                  <StatusBadge value={message.status} />
                </div>
                <div className="mt-2 text-graphite">{message.body}</div>
              </div>
            ))}
          </div>
        </DetailPanel>
        <WabaWorkflowPanel conversationId={selected?.id} />
      </div>
    </section>
  );
}
