# UIOS Property Command Center

## Pitch Friendly Pilot Satu Halaman

UIOS Property Command Center adalah command center sales intelligence dan deal recovery untuk cabang properti di Indonesia.

Produk ini membantu agen dan manajer menjawab pertanyaan harian yang biasanya tidak dijawab CRM generik:

- Lead mana yang harus ditindaklanjuti hari ini?
- Buyer mana cocok dengan listing mana?
- Pesan WABA/inbound mana yang masih perlu review manusia?
- Listing mana terlihat menarik dibanding bukti sold comp?
- Agen mana yang overload?
- Di mana potensi revenue cabang bocor?

## Untuk Siapa

Friendly pilot pertama cocok untuk satu cabang properti atau tim agency kecil yang dipercaya, dengan:

- 3-15 agen;
- listing aktif;
- permintaan buyer/renter;
- komunikasi berat di WhatsApp;
- manajer yang khawatir follow-up terlewat, data dobel, atau visibilitas tim lemah.

## Masalah Yang Diselesaikan

Mayoritas tim properti sudah punya lead, listing, permintaan buyer, chat WhatsApp, dan pengetahuan manajer. Masalahnya, semua sinyal itu tersebar.

UIOS menyatukan sinyal tersebut ke satu workflow:

- import dan bersihkan data lead/listing/request;
- tampilkan action agen untuk hari ini;
- match demand buyer dengan supply listing;
- simpan bukti sumber;
- tampilkan leakage dan workload untuk manajer;
- jaga balasan WABA tetap draft/approval saja.

## Kenapa Ini Bukan CRM Generik

UIOS spesifik untuk properti:

- memahami bahasa budget properti Indonesia seperti `1.5M`, `1500jt`, dan `800jt-1.5M`;
- menormalisasi area properti Surabaya dan macro area;
- memisahkan request buyer dan renter;
- mencocokkan permintaan buyer ke listing dengan score yang bisa dijelaskan;
- menjaga sold comps terpisah dari listing aktif;
- menampilkan radar deal dan warning bukti kurang;
- memberi manajer visibilitas leakage cabang, bukan hanya penyimpanan kontak.

## Yang Termasuk Friendly Pilot

- setup satu cabang;
- demo user/role;
- import terawasi untuk sample lead, listing, buyer/renter request, dan sold comps;
- dashboard agen dan action queue;
- matching listing/request;
- inbox WABA receive-only/dev-ingest;
- draft balasan Bahasa Indonesia deterministik;
- approval queue;
- view manajer dan HQ;
- audit log dan tampilan bukti sumber;
- review feedback mingguan.

## Yang Tidak Termasuk

- tidak ada live WABA send;
- tidak ada integrasi Meta API;
- tidak ada live LLM call;
- tidak ada auto-reply;
- tidak ada WhatsApp Web scraping;
- tidak ada unofficial WhatsApp API;
- tidak ada integrasi payment/billing;
- tidak ada jaminan closing atau jaminan valuasi;
- tidak ada SLA enterprise production.

## Batas Keamanan

- Semua outbound candidate tetap draft/review saja.
- Approval hanya mengubah status draft, bukan mengirim pesan.
- Import selalu preview/commit terawasi, bukan scraping tersembunyi.
- Bukti sumber disimpan saat tersedia.
- Setiap mutasi bermakna punya jalur audit.
- Tenant, actor, approval, bukti sumber, atau config integrasi yang hilang akan fail closed.

## Outcome Yang Diharapkan

Pilot ini harus membuktikan apakah cabang bisa:

- mengurangi follow-up terlambat;
- meningkatkan lead yang punya `next_action_at`;
- triage pesan WABA/inbound setiap hari;
- memakai buyer-listing matching tiap minggu;
- memberi manajer visibilitas workload dan leakage yang lebih jelas;
- melacak kualitas import dan bukti sumber;
- memutuskan apakah paid branch pilot layak dilanjutkan.
