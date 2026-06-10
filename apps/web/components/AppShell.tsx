import Link from "next/link";
import { Building2, ClipboardCheck, Gauge, GitCompare, Inbox, ListChecks, LogIn, Mail, MapPinned, MessageSquare, Radar, Shield, SlidersHorizontal, Upload, UserPlus, UserRoundCog, Users } from "lucide-react";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: Gauge },
  { href: "/leads", label: "Lead", icon: Users },
  { href: "/listings", label: "Listing", icon: Building2 },
  { href: "/buyer-requests", label: "Permintaan Pembeli/Penyewa", icon: MapPinned },
  { href: "/matches", label: "Matching", icon: GitCompare },
  { href: "/waba-inbox", label: "Inbox WABA", icon: Inbox },
  { href: "/approvals", label: "Persetujuan", icon: ClipboardCheck },
  { href: "/imports", label: "Impor", icon: Upload },
  { href: "/deal-radar", label: "Radar Deal", icon: Radar },
  { href: "/manager", label: "Manajer", icon: ListChecks },
  { href: "/hq", label: "HQ", icon: MessageSquare },
  { href: "/branch-admin", label: "Admin Cabang", icon: SlidersHorizontal },
  { href: "/branch-admin/invites", label: "Undangan", icon: UserPlus },
  { href: "/branch-admin/auth-email-events", label: "Riwayat Email", icon: Mail },
  { href: "/super-admin", label: "Super Admin", icon: Shield },
  { href: "/account/session", label: "Sesi Akun", icon: UserRoundCog },
  { href: "/login", label: "Masuk", icon: LogIn }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-mist">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-line bg-white px-4 py-5 lg:block">
        <div className="mb-7">
          <div className="text-sm font-bold uppercase tracking-[0.16em] text-teal">UIOS</div>
          <div className="mt-1 text-lg font-semibold text-ink">Property Command Center</div>
        </div>
        <nav className="space-y-1">
          {nav.map((item) => {
            const Icon = item.icon;
            return (
              <Link key={item.href} href={item.href} className="flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-graphite hover:bg-mist">
                <Icon size={17} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-10 border-b border-line bg-white/95 px-4 py-3 backdrop-blur lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-ink">UIOS Property Command Center SaaS</div>
              <div className="text-xs text-graphite">Pengiriman pesan harus disetujui manusia · WABA dalam mode terima pesan saja · data dipisahkan per organisasi</div>
            </div>
            <button disabled className="rounded-md border border-line bg-mist px-3 py-2 text-xs font-semibold text-graphite disabled:cursor-not-allowed disabled:opacity-70">
              Mode Kirim Nonaktif
            </button>
          </div>
        </header>
        <main className="px-4 py-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
