# Scope Friendly Pilot

## Scope Rekomendasi

Mulai dari satu cabang terpercaya.

Ukuran cabang:

- minimum: 3-5 agen;
- ideal: 5-15 agen.

Durasi:

- 30 hari untuk demo pilot ringan;
- 45-60 hari untuk pilot workflow cabang yang lebih serius.

## Workflow Yang Termasuk

- setup agen/user;
- setup branch manager;
- import lead terawasi;
- import listing terawasi;
- import buyer/renter request terawasi;
- import sold-comp terawasi;
- agent action queue;
- visibilitas follow-up dan task survei;
- buyer-listing matching;
- inbox WABA receive-only/dev-ingest;
- draft balasan Bahasa Indonesia deterministik;
- approval queue;
- dashboard manajer;
- placeholder/rollup HQ;
- audit log dan review bukti sumber.

## Mode Data

Semua input data pilot bersifat supervised:

- preview CSV/JSON/text lebih dulu;
- commit hanya row valid;
- warning dan row rejected direview;
- bukti sumber disimpan saat tersedia;
- tidak ada scraping tersembunyi.

## Mode Messaging

Messaging friendly pilot aman secara default:

- WABA receive-only atau dev-ingest saja;
- draft reply saja;
- approval queue saja;
- tidak ada live WABA send;
- tidak ada autonomous outbound;
- tidak ada Meta API call.

## Tidak Termasuk

- jaminan sales outcome;
- jaminan valuasi atau appraisal;
- live WABA send;
- live LLM;
- SLA production;
- integrasi billing/payment;
- deployment enterprise penuh;
- portal customer custom;
- automasi ad account.

## Metrik Sukses

Lacak mingguan:

- lead dengan `next_action_at`;
- follow-up terlambat;
- due action selesai;
- jumlah WABA needs-reply;
- approval waiting/approved/rejected;
- listing yang diimport;
- buyer/renter request yang diimport;
- match run;
- warning/rejected row import;
- cakupan bukti sumber;
- pemakaian dashboard manajer.

## Keputusan Akhir Pilot

Di akhir pilot, putuskan:

- lanjut friendly pilot;
- pause dan bersihkan data;
- konversi ke paid diagnostic pilot;
- konversi ke paid branch pilot;
- tidak lanjut.

Jangan pindah ke paid branch pilot sampai gate support, staging, monitoring, onboarding, dan data policy sudah terpenuhi.
