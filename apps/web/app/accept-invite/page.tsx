import { AcceptInviteForm } from "../../components/AcceptInviteForm";
import { PageHeader } from "../../components/PageHeader";

export default async function AcceptInvitePage({ searchParams }: { searchParams?: Promise<Record<string, string | string[] | undefined>> }) {
  const params = searchParams ? await searchParams : {};
  const value = params.token;
  const token = Array.isArray(value) ? value[0] || "" : value || "";
  return (
    <div className="grid gap-5">
      <PageHeader title="Terima Undangan" description="Buat password untuk akun cabang. Token undangan masih manual-copy sampai email delivery dikonfigurasi." />
      <AcceptInviteForm initialToken={token} />
    </div>
  );
}
