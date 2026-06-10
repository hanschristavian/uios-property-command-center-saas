const styles: Record<string, string> = {
  HOT: "bg-red-50 text-red-700 border-red-200",
  WARM: "bg-amber-50 text-amber-800 border-amber-200",
  COLD: "bg-slate-50 text-slate-700 border-slate-200",
  OVERDUE: "bg-red-50 text-red-700 border-red-200",
  NEEDS_REPLY: "bg-amber-50 text-amber-800 border-amber-200",
  WAITING_APPROVAL: "bg-teal-50 text-teal-800 border-teal-200",
  BLOCKED: "bg-stone-100 text-stone-700 border-stone-300",
  ACTIVE: "bg-emerald-50 text-emerald-800 border-emerald-200",
  OPEN: "bg-sky-50 text-sky-800 border-sky-200",
  DRAFT: "bg-zinc-50 text-zinc-700 border-zinc-200",
  APPROVED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  REJECTED: "bg-red-50 text-red-700 border-red-200",
  UNDER_MARKET_STRONG: "bg-emerald-50 text-emerald-800 border-emerald-200",
  UNDER_MARKET_WEAK: "bg-lime-50 text-lime-800 border-lime-200",
  FAIR: "bg-sky-50 text-sky-800 border-sky-200",
  OVERPRICED: "bg-red-50 text-red-700 border-red-200",
  INSUFFICIENT_SOLD_COMPS: "bg-zinc-50 text-zinc-700 border-zinc-200"
};

export function StatusBadge({ value }: { value?: string | null }) {
  const label = value || "BLOCKED";
  return (
    <span className={`inline-flex min-w-0 items-center rounded border px-2 py-1 text-xs font-semibold ${styles[label] || styles.BLOCKED}`}>
      {displayStatus(label)}
    </span>
  );
}

function displayStatus(value: string) {
  const labels: Record<string, string> = {
    HOT: "HOT",
    WARM: "WARM",
    COLD: "COLD",
    OVERDUE: "TERLAMBAT",
    NEEDS_REPLY: "PERLU DIBALAS",
    WAITING_APPROVAL: "MENUNGGU APPROVAL",
    BLOCKED: "DIBLOKIR",
    ACTIVE: "AKTIF",
    OPEN: "TERBUKA",
    DRAFT: "DRAFT",
    APPROVED: "DISETUJUI",
    REJECTED: "DITOLAK",
    UNDER_MARKET_STRONG: "DI BAWAH PASAR KUAT",
    UNDER_MARKET_WEAK: "DI BAWAH PASAR LEMAH",
    FAIR: "WAJAR",
    OVERPRICED: "TERLALU MAHAL",
    INSUFFICIENT_SOLD_COMPS: "BUKTI SOLD COMP KURANG"
  };
  return labels[value] || value;
}
