# Langkah Berikutnya Friendly Pilot

Tanggal: 2026-05-23

Readiness saat ini: `FRIENDLY_PILOT_READY`

Paid branch pilot gate: `BLOCKED_FOR_PAID_BRANCH_PILOT`

## Cara Menjalankan Demo

1. Konfirmasi service lokal:

```bash
make saas-boot-check
make saas-health-check
./scripts/pilot_readiness_check.sh
./scripts/deployment_readiness_check.sh
```

2. Pastikan seeded demo data tersedia:

```bash
make seed-demo
```

3. Start API dan web app jika belum berjalan.

4. Jalankan walkthrough:

- `/dashboard`;
- `/imports`;
- `/listings`;
- `/buyer-requests`;
- `/matches`;
- `/deal-radar`;
- `/waba-inbox`;
- `/approvals`;
- `/manager`;
- `/hq`.

5. Gunakan `docs/pilot_packet/02_DEMO_WALKTHROUGH.md` sebagai panduan client-facing.

## Demo Pertama Ke Siapa

Audience ideal pertama:

- satu branch manager terpercaya;
- satu senior agent yang menangani lead harian;
- satu admin/operator yang implementation-minded;
- optional observer HQ/owner.

Hindari demo pertama dengan:

- audience seluruh perusahaan;
- klien yang mengharapkan live WABA send;
- klien yang ingin pengganti website publik;
- klien yang meminta jaminan sales uplift.

## Feedback Yang Dikumpulkan

Gunakan `docs/pilot_packet/07_DEMO_FEEDBACK_FORM.md`.

Pertanyaan prioritas:

- Apakah action queue menyelesaikan kebingungan harian?
- Apakah matching menghemat waktu?
- Apakah bukti sumber meningkatkan trust?
- Apakah receive-only WABA draft/approval berguna?
- Apakah manajer akan memakai ini tiap minggu?
- Apa yang harus diperbaiki sebelum dipakai harian?
- Apa yang membuat ini layak dibayar?

## Readiness Untuk Paid Pilot

Paid branch pilot membutuhkan:

- staging target bernama;
- staging deployment run;
- external monitoring/alert check;
- support owner dan backup support owner;
- checklist onboarding cabang selesai;
- data policy/DPA disepakati;
- operating plan billing/payment;
- rollback drill;
- tidak ada unauthorized outbound path.

Lacak di `docs/PAID_BRANCH_PILOT_GATE.md`.

## Yang Tidak Boleh Dijanjikan

Jangan menjanjikan:

- automatic WhatsApp replies;
- live WABA send;
- live Meta integration;
- live LLM copilot;
- guaranteed sales;
- guaranteed valuation;
- full enterprise SLA;
- deployment production sebelum gate staging/support/monitoring pass.

Posisikan next step sebagai supervised friendly pilot atau paid diagnostic pilot, bukan rollout enterprise penuh.
