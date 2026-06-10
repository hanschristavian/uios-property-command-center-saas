# Ringkasan Safety Dan Compliance

## Janji Safety Utama

UIOS Property Command Center dirancang sebagai sistem workflow dengan persetujuan manusia. Sistem ini tidak diam-diam mengirim pesan, tidak scraping WhatsApp, dan tidak membuat klaim valuasi yang tidak didukung.

## Tidak Ada Auto-Send Tersembunyi

- Tidak ada endpoint kirim WABA di MVP.
- Approval hanya mengubah status draft.
- Kontrol action agen tidak mengirim pesan ke klien.
- Modul kirim di masa depan harus terpisah, eksplisit, manual, sadar approval, dan diaudit.

## Tidak Ada WhatsApp Scraping

Yang dilarang:

- WhatsApp Web scraping;
- akses database/API WhatsApp privat;
- automasi reply tersembunyi;
- automasi clear-chat;
- automasi contact-client.

Yang diizinkan untuk friendly pilot:

- paste/JSON import supervised;
- export/backfill supervised;
- flow demo WABA receive-only/dev-ingest.

## Tidak Ada Live LLM

MVP tidak memanggil API live LLM.

Yang diizinkan:

- lead summary deterministik;
- draft Bahasa Indonesia deterministik;
- matching dan value check deterministik.

Yang tidak diizinkan:

- fakta halusinatif;
- negosiasi otonom;
- pengiriman reply otomatis;
- klaim valuasi yang tidak didukung.

## Tidak Ada Jaminan Valuasi

Output sold-comps dan deal-radar adalah decision support saja.

Output ini bukan:

- appraisal legal;
- jaminan market value;
- jaminan closing price;
- nasihat finansial.

Bukti sold-comp yang lemah atau hilang menurunkan confidence dan harus memicu review manual.

## Bukti Sumber

Sistem dapat menyimpan:

- source message key;
- source chat;
- sender;
- timestamp;
- raw source text di konteks detail;
- import batch id;
- source hash;
- sold-comp fingerprint.

List view harus merangkum bukti tanpa menampilkan raw text penuh.

## Audit Log

Write/action bermakna harus bisa diaudit, termasuk:

- import;
- lead;
- listing;
- buyer/renter request;
- match run;
- WABA inbound ingest;
- draft creation;
- approval approve/reject;
- task/action;
- value check.

## Akses Tenant Dan Cabang

Akses data dibatasi berdasarkan organization dan branch context.

Tenant context yang hilang harus fail closed. Akses cross-tenant tidak diizinkan.

## Penghapusan Dan Retensi Data

Sebelum paid pilot, klien dan implementation owner harus menetapkan:

- periode retensi data;
- proses permintaan penghapusan;
- periode retensi backup;
- kebijakan retensi raw source text;
- siapa yang boleh export data;
- proses offboarding.
