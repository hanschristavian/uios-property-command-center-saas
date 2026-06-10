import { getSuperAdminOrganizations } from "../../../lib/api";
import { DataTable } from "../../../components/DataTable";
import { PageHeader } from "../../../components/PageHeader";

export const dynamic = "force-dynamic";

export default async function SuperAdminOrganizationsPage() {
  const payload = await getSuperAdminOrganizations();
  return (
    <section>
      <PageHeader title="Organization" description="Registry tenant milik platform. Pembuatan tenant dan akses support adalah aksi API yang diaudit." blockedReason={payload.blockedReason} />
      <DataTable rows={payload.data} columns={[{ key: "name", label: "Nama" }, { key: "slug", label: "Slug" }, { key: "status", label: "Status", status: true }, { key: "created_at", label: "Dibuat" }]} />
    </section>
  );
}
