import { LogoutPanel } from "../../components/LogoutPanel";
import { PageHeader } from "../../components/PageHeader";

export default function LogoutPage() {
  return (
    <div className="grid gap-5">
      <PageHeader title="Logout" description="Cabut session server saat ini. Tidak ada pesan yang dikirim ke klien." />
      <LogoutPanel />
    </div>
  );
}
