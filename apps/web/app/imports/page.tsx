import { DataTable } from "../../components/DataTable";
import { ImportWorkflowPanel } from "../../components/ImportWorkflowPanel";
import { PageHeader } from "../../components/PageHeader";
import { getImportJobs } from "../../lib/api";

export const dynamic = "force-dynamic";

export default async function ImportsPage() {
  const payload = await getImportJobs();
  return (
    <section>
      <PageHeader title="Import" description="Backfill paste/JSON terawasi untuk listing, permintaan buyer, lead, dan sold comps. Tidak ada scraping atau automasi WhatsApp tersembunyi." blockedReason={payload.blockedReason} />
      <ImportWorkflowPanel />
      <div className="mt-6">
        <DataTable
          rows={payload.data as unknown as Record<string, unknown>[]}
          columns={[
            { key: "id", label: "Job Import" },
            { key: "import_type", label: "Tipe" },
            { key: "source_type", label: "Sumber" },
            { key: "status", label: "Status", status: true },
            { key: "summary", label: "Ringkasan" },
            { key: "created_at", label: "Dibuat" }
          ]}
        />
      </div>
    </section>
  );
}
