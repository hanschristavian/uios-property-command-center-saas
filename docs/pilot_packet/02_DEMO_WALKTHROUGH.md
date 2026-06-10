# Walkthrough Demo Friendly Pilot

Dokumen ini adalah panduan client-facing untuk cabang/tim terpercaya. Demo harus praktis dan tidak menjanjikan kemampuan production yang belum diaktifkan.

## Positioning Demo

Katakan:

```text
Ini demo friendly pilot yang supervised. Tujuannya menunjukkan bagaimana cabang properti bisa mengurangi follow-up yang hilang, mencocokkan buyer dengan listing, dan mengelola review WABA dengan aman. Sistem ini tidak mengirim pesan ke klien secara otomatis.
```

## 1. Mulai Dari Dashboard

Buka `/dashboard`.

Tunjukkan:

- follow-up hari ini;
- action terlambat;
- lead hot/warm/cold;
- task survei;
- inbound WABA terbaru;
- jumlah approval menunggu;
- peluang match teratas;
- item terblokir.

Jelaskan:

```text
Ini cockpit agen. Tujuannya bukan sekadar menyimpan kontak, tetapi menunjukkan apa yang perlu ditindaklanjuti hari ini.
```

## 2. Agent Action Queue

Tunjukkan satu action yang jatuh tempo.

Sorot:

- tipe action;
- label lead/contact/conversation;
- prioritas;
- alasan due;
- `why_am_i_seeing_this`;
- kontrol Selesai, Tunda, Nurture, Sembunyikan.

Klik `Selesai` hanya untuk action demo yang aman.

Katakan:

```text
Ini memperbarui action queue dan audit trail. Tidak ada pesan yang dikirim ke klien.
```

## 3. Import Sample Data

Buka `/imports`.

Jalankan preview sebelum commit:

- lead;
- listing;
- buyer/renter request;
- sold comps.

Jelaskan:

- preview menyiapkan bukti lebih dulu;
- hanya row valid yang di-commit;
- warning dan row rejected tetap terlihat;
- duplicate/source key membantu mencegah data kotor;
- import adalah backfill terawasi, bukan scraping.

## 4. Listing

Buka `/listings`.

Tunjukkan:

- area;
- harga;
- tipe properti;
- LT/LB;
- kamar tidur/kamar mandi;
- status/freshness;
- ringkasan bukti sumber.

Jika detail dibuka, tunjukkan bukti sumber dan raw text hanya di konteks detail.

## 5. Permintaan Pembeli dan Penyewa

Buka `/buyer-requests`.

Tunjukkan:

- range budget;
- area minat;
- tipe properti;
- pembiayaan;
- timeline;
- request type: `BUYER`, `RENTER`, atau `UNKNOWN`.

Jelaskan:

```text
Demand buyer dan renter dipisahkan supaya matching tidak mencampur demand sewa dengan listing jual secara default.
```

## 6. Matching

Jalankan atau tampilkan match yang sudah ada.

Buka `/matches`.

Tunjukkan:

- kandidat ranking;
- score;
- confidence;
- bullet penjelasan;
- alasan terblokir.

Katakan:

```text
Versi pertama ini deterministik dan bisa dijelaskan. Tidak perlu live AI untuk score matching.
```

## 7. Radar Deal

Buka `/deal-radar`.

Tunjukkan section:

- deal aktif terbaik;
- negosiasi wajar;
- terlalu mahal;
- bukti kurang.

Katakan dengan jelas:

```text
Ini decision support saja. Bukan appraisal formal dan bukan valuasi yang dijamin.
```

## 8. Inbox WABA Receive-Only

Buka `/waba-inbox`.

Tunjukkan:

- conversation inbound;
- isi pesan;
- ekstraksi lead summary;
- pembuatan draft.

Jelaskan:

- WABA receive-only/dev-ingest untuk MVP ini;
- tidak ada live Meta API call;
- tidak ada auto-reply;
- draft deterministik dibuat untuk review manusia.

## 9. Approval Queue

Buka `/approvals`.

Tunjukkan:

- draft menunggu;
- aksi approve/reject;
- status draft setelah keputusan.

Katakan:

```text
Approval hanya mengubah status draft. Tidak ada endpoint kirim di MVP ini.
```

## 10. View Manajer

Buka `/manager`.

Tunjukkan:

- lead by stage;
- follow-up terlambat;
- task survei;
- workload agen;
- approval pending;
- WABA perlu dibalas;
- peluang matching;
- warning kualitas import;
- ringkasan action leakage.

Tanya manajer:

```text
Apakah ini membantu review follow-up dan leakage mingguan?
```

## 11. View HQ

Buka `/hq`.

Tunjukkan:

- perbandingan cabang;
- ringkasan pipeline;
- agen aktif;
- supply/demand area;
- bukti sold comp per area.

Posisikan sebagai visibilitas regional/HQ di masa depan, bukan layar harian utama agen.

## 12. Tutup Dengan Safety

Akhiri dengan menegaskan:

- tidak ada auto-send tersembunyi;
- approval tidak mengirim pesan;
- tidak ada live Meta API;
- tidak ada live LLM;
- tidak ada scraping;
- semua import supervised;
- sold comps adalah decision support saja;
- paid pilot butuh staging, support, monitoring, data policy, dan billing gate.
