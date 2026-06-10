# Template Permintaan Data

Minta cabang friendly pilot menyiapkan sample paling kecil yang tetap berguna. Jangan meminta full production export sebelum cabang menyetujui scope pilot.

## 1. Agen Dan User

Siapkan:

- nama lengkap;
- email;
- nomor telepon jika dipakai internal;
- role: agen, branch manager, HQ/admin;
- assignment cabang;
- status aktif/nonaktif.

## 2. Sample Listing

Ukuran sample rekomendasi:

- 30-100 listing aktif untuk demo pertama;
- sertakan beberapa contoh stale/sold jika berguna untuk QA.

Field:

- judul;
- area;
- harga;
- tipe properti;
- LT;
- LB;
- kamar tidur;
- kamar mandi;
- status;
- tanggal/status freshness;
- owner/agen/source contact jika tersedia.

## 3. Sample Buyer/Renter Request

Ukuran sample rekomendasi:

- 20-50 buyer/renter request.

Field:

- identitas contact/buyer;
- request type: `BUYER`, `RENTER`, atau `UNKNOWN`;
- area minat;
- budget minimum;
- budget maksimum;
- tipe properti;
- pembiayaan: KPR/cash/unknown;
- timeline;
- status;
- raw source text jika tersedia.

## 4. Sample Lead

Ukuran sample rekomendasi:

- 20-50 lead aktif atau lost terbaru.

Field:

- display name;
- nomor telepon;
- source channel;
- stage/status lead;
- assigned agent;
- tanggal next action jika diketahui;
- catatan;
- budget/area/timeline jika diketahui;
- do-not-contact flag jika berlaku.

## 5. Sample Sold Comp

Ukuran sample rekomendasi:

- 10-30 row bukti sold jika tersedia.

Field:

- area;
- harga terjual;
- tipe properti;
- LT/LB jika diketahui;
- tanggal terjual jika diketahui;
- confidence/source;
- source listing id atau message key jika tersedia.

Pengingat:

```text
Sold comps adalah decision support saja. Bukan valuasi yang dijamin.
```

## 6. Bukti Sumber

Siapkan ini jika tersedia:

- `source_message_key`;
- `source_chat`;
- `source_sender`;
- `source_timestamp`;
- `raw_post_text`;
- `import_batch_id`;
- `source_hash`;
- `source_confidence`;
- duplicate/repost key jika diketahui;
- sold-comp fingerprint jika diketahui.

## 7. Catatan Kesiapan WABA

Untuk friendly pilot:

- daftar channel WhatsApp/WABA saat ini;
- tentukan siapa yang mereview inbound message;
- tentukan owner approval balasan;
- catat apakah WABA saat ini official atau informal;
- konfirmasi pilot tidak memakai scraping tersembunyi atau auto-send.

Jangan berikan kredensial WABA/Meta live untuk friendly pilot kecuali scope live integration terpisah sudah disetujui.

## 8. Consent Dan Perjanjian No-Scraping

Klien perlu mengonfirmasi:

- mereka punya izin memakai sample data untuk pilot;
- contact do-not-contact sudah ditandai;
- data WhatsApp diberikan lewat import/export supervised atau channel resmi saja;
- tidak meminta WhatsApp Web scraping;
- tidak meminta messaging klien otomatis;
- retensi dan penghapusan data akan disepakati sebelum paid pilot.
