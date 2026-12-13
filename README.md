# Display Informasi BMKG (GitHub Pages)

Slideshow 10 slide untuk layar informasi. GitHub Actions menarik data terbuka BMKG tiap 15 menit, lalu menerbitkan situs ke GitHub Pages.

| Slide | Sumber |
|---|---|
| Prakiraan cuaca 10 kecamatan Samarinda | OTOMATIS · api.bmkg.go.id/publik/prakiraan-cuaca |
| Gempa | OTOMATIS · data.bmkg.go.id (autogempa, gempadirasakan) |
| Peringatan dini | OTOMATIS (disaring kata kunci wilayah) · bmkg.go.id/alerts/nowcast/id |
| ISPU, FDRS, SiCASMA, HTH, dasarian, maritim, gambar radar/satelit | MANUAL · `data/manual.json` |

## Langkah (ada checkpoint)

1. **Buat repo** di GitHub (mis. `display-bmkg`), upload seluruh isi folder ini ke branch `main`.
   - ✅ Cek: folder `.github/workflows/deploy.yml` ikut terupload.
2. **Aktifkan Pages**: Settings → Pages → *Build and deployment* → Source: **GitHub Actions**.
3. **Isi kode wilayah**: edit `config.json`, kode `adm4` sudah terisi dengan kelurahan pertama (`64.72.KK.1001`) tiap kecamatan sebagai wakil. API BMKG hanya melayani level kelurahan/desa, bukan kecamatan; ganti dengan kelurahan lain bila ingin yang lebih sentral.
   - ✅ Cek: buka `https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=KODEANDA` di browser, harus muncul JSON.
4. **Jalankan pertama kali**: tab Actions → *Build & Deploy Display BMKG* → Run workflow.
   - ✅ Cek: job hijau; log menampilkan `OK -> site/data.json`. Peringatan kuning `::warning::` berarti satu sumber gagal (data lama dipakai), bukan error fatal.
5. **Buka** `https://USERNAME.github.io/NAMA-REPO/` di layar display. Tekan `F` untuk layar penuh.
   - ✅ Cek: angka cuaca dan gempa berubah sesuai data BMKG.
6. **Ganti data manual**: edit `data/manual.json` (gambar radar/satelit/FDRS isi di `gambar`), commit → situs terbit ulang otomatis.
7. **Hilangkan badge "DATA CONTOH"**: setelah semua bagian manual berisi data asli, set `"label": ""` di `data/manual.json`.

## Catatan
- **Wajib mencantumkan BMKG** sebagai sumber data (sudah ada di teks berjalan).
- Batas BMKG 60 permintaan/menit/IP; skrip memberi jeda 1 detik antar kota. Prakiraan BMKG diperbarui 2x sehari.
- Cron GitHub bisa terlambat beberapa menit, dan workflow terjadwal dinonaktifkan GitHub bila repo tidak ada aktivitas 60 hari (klik *Enable* lagi di tab Actions).
- Peringatan dini: format RSS nowcast belum diuji dengan data live. Bila hasilnya kosong atau janggal, lihat log lalu sesuaikan `parse_nowcast()` di `scripts/build_data.py`.
- Bila versi action (`checkout@v4`, dll.) dinyatakan usang, naikkan nomor versinya.
- Uji lokal: `python scripts/build_data.py` lalu `cd site && python -m http.server 8000`.
