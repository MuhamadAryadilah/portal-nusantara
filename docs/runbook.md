# Runbook Portal Nusantara

Dokumen ini panduan kerja untuk repo portal-nusantara: cara menjalankan,
aturan kerja tim, cara rilis, dan cara menangani insiden.

## 1. Gambaran project

Portal Nusantara adalah aplikasi web kecil berbasis Python Flask.
Saat ini hanya ada satu endpoint: GET /health, yang mengembalikan status,
nama layanan, dan versi.

Struktur repo:

    app/                  kode aplikasi (app/main.py)
    tests/                tes otomatis (pytest)
    docs/                 dokumentasi (dokumen ini)
    .github/workflows/    pipeline CI/CD (ci.yml dan publish.yml)
    Dockerfile            resep image container
    requirements.txt      daftar library beserta versinya

### Menjalankan secara lokal

    python -m venv venv
    .\venv\Scripts\python -m pip install -r requirements.txt
    .\venv\Scripts\python app\main.py

Buka http://127.0.0.1:8000/health. Hasilnya JSON berisi status ok.

### Menjalankan tes

    .\venv\Scripts\python -m pytest

### Menjalankan dengan Docker

    docker build -t portal-nusantara:dev .
    docker run -d --name portal -p 8000:8000 portal-nusantara:dev
    docker stop portal
    docker rm portal

## 2. Aturan kerja

### Branch

Branch main selalu dijaga siap rilis. Dilarang push langsung ke main.
Semua perubahan lewat branch lalu pull request (PR).

Penamaan branch:

- feature/<nama>   fitur baru
- bugfix/<nama>    perbaikan bug biasa
- hotfix/<nama>    perbaikan darurat pada versi yang sudah dirilis
- docs/<nama>      perubahan dokumentasi

### Pesan commit

Format: <jenis>: <deskripsi singkat>

- feat:   fitur baru
- fix:    perbaikan bug
- test:   menambah atau mengubah tes
- chore:  pekerjaan pendukung (dependensi, setup)
- ci:     perubahan pipeline
- docs:   perubahan dokumentasi

Satu commit untuk satu maksud. Perubahan perilaku aplikasi wajib datang
bersama tesnya dalam PR yang sama.

### Pull request

- Judul PR harus sesuai isi perubahan.
- Pipeline CI harus hijau sebelum merge.
- Setelah merge: git switch main, git pull, lalu hapus branch.

### Yang tidak boleh masuk repo

File .env, folder venv, dan kredensial apa pun. Daftar lengkapnya ada di
.gitignore dan .dockerignore.

## 3. Alur CI/CD

Ada dua pipeline di .github/workflows/.

### ci.yml (pengecekan kualitas)

Jalan pada setiap pull request dan setiap push ke main. Ada dua job:

- test: memasang Python 3.12 dan library, lalu menjalankan pytest.
- docker-build: membangun image dari Dockerfile, menjalankan container,
  lalu memanggil /health sebagai smoke test.

Hasil job muncul sebagai centang hijau atau silang merah di halaman PR.
Aturan proteksi main mewajibkan PR lolos check sebelum merge.

Catatan penting: CI hijau hanya menjamin bagian yang dites. Endpoint baru
tanpa tes bisa lolos CI walau rusak.

### publish.yml (penerbitan image)

Jalan hanya saat ada tag berawalan v (misalnya v1.2.2). Pipeline membangun
image dan menyimpannya di GitHub Container Registry (GHCR) dengan nama:

    ghcr.io/<pemilik huruf kecil>/portal-nusantara:<tag>

Autentikasi memakai GITHUB_TOKEN yang dibuat otomatis oleh GitHub. Tidak ada
password yang ditulis di kode.

## 4. Cara rilis

### Aturan penomoran versi (semantic versioning)

Format MAJOR.MINOR.PATCH, misalnya v1.2.3.

- PATCH naik untuk perbaikan bug (v1.2.1 menjadi v1.2.2).
- MINOR naik untuk fitur baru yang tidak merusak yang lama (v1.2.2 menjadi v1.3.0).
- MAJOR naik untuk perubahan yang bisa merusak pengguna lama (v1.3.0 menjadi v2.0.0).

### Langkah rilis

1. Pastikan semua PR yang akan dirilis sudah di-merge dan CI di main hijau
   (tab Actions).
2. Pindah ke main dan pastikan terbaru:

       git switch main
       git pull
       git log --oneline --first-parent -3

3. Setelah memastikan commit teratas adalah merge PR yang dimaksud, buat tag beranotasi (annotated) dengan pesan, lalu kirim:

       git tag -a v1.2.3 -m "Ringkasan perubahan"
       git push origin v1.2.3

4. Buka tab Actions. Run Publish Image menunggu persetujuan environment
   production. Klik Review deployments, centang production, lalu Approve and
   deploy. Tunggu job publish hijau.
5. Cek image muncul di Packages pada halaman repo.
6. Buat GitHub Release dari tag tersebut dengan catatan perubahan.

### Aturan tag

Tag dan Release yang sudah terbit tidak boleh dihapus atau dipindahkan,
walau versinya bermasalah. Versi bermasalah diberi catatan peringatan di
Release-nya, lalu ditimpa versi baru yang sehat.

## 5. Cara rollback saat insiden

Urutan kerja: pulihkan layanan dulu, perbaiki belakangan.

### Langkah A: kenali masalah

- Cek gejala: kode respons (misalnya 500) pada endpoint yang bermasalah.
- Cek penyebab: log container.

      docker logs portal

  Baca traceback dari bawah ke atas. Baris terakhir adalah jenis error,
  baris di atasnya adalah lokasinya.

### Langkah B: pulihkan layanan ke versi sehat terakhir

Gunakan tag versi sehat terakhir, misalnya v1.1.0.

    docker stop portal
    docker rm portal
    git switch --detach v1.1.0
    git describe --tags
    docker build -t portal-nusantara:v1.1.0 .
    git switch main
    docker run -d --name portal -p 8000:8000 portal-nusantara:v1.1.0

Di lingkungan dengan registry, langkah build diganti docker pull image
versi tersebut dari GHCR.

Verifikasi:

    curl.exe -i http://127.0.0.1:8000/health

Tunggu beberapa detik setelah container menyala sebelum mengetes, karena
server butuh waktu untuk siap.

### Langkah C: bersihkan main

Perubahan bermasalah masih ada di main. Batalkan lewat PR, jangan langsung ke main.

Jika yang dibatalkan adalah merge commit dari PR, gunakan opsi -m 1
(pertahankan sisi main, buang sisi branch):

    git switch main
    git pull
    git log --oneline --first-parent -4
    git switch -c bugfix/revert-<nama>
    git revert -m 1 --no-edit <ID merge commit>
    git push -u origin bugfix/revert-<nama>

Buka PR, tunggu CI hijau, lalu merge.

### Langkah D: rilis versi perbaikan

Naikkan PATCH dan ikuti langkah rilis di bagian 4. Contoh: v1.2.0 bermasalah,
rilis v1.2.1 setelah revert. Tambahkan catatan peringatan pada Release v1.2.0.

## 6. Hotfix

Dipakai saat ada bug mendesak pada versi yang sudah dirilis, sementara
pekerjaan fitur lain masih setengah jadi.

1. Simpan pekerjaan yang belum di-commit:

       git stash push -m "wip nama-fitur"

2. Buat branch hotfix dari main (bukan dari branch fitur):

       git switch main
       git pull
       git switch -c hotfix/<nama>

3. Perbaiki bug beserta tesnya, commit, push, buka PR, tunggu CI hijau, merge.
4. Rilis versi PATCH baru dengan langkah di bagian 4.
5. Kembali ke pekerjaan fitur dan ambil perbaikan hotfix:

       git switch <branch-fitur>
       git cherry-pick <ID commit hotfix>
       git stash pop

cherry-pick membuat salinan commit dengan ID baru. Karena itu git branch -d
bisa menolak menghapus branch fitur dengan pesan "not fully merged".

## 7. Masalah yang pernah terjadi dan pelajarannya

### v1.2.0: endpoint /info error 500

Endpoint baru lolos CI karena tidak ada tesnya. Baru ketahuan saat dijalankan.
Pelajaran: endpoint baru wajib datang bersama tesnya. Pengecekan monitoring
yang hanya memanggil /health tidak menangkap error pada endpoint lain.

### Nomor versi di kode tidak sinkron dengan tag

Field versi pada /health ditulis manual di kode dan tertinggal di 1.1.0
padahal rilis sudah v1.2.1. Diperbaiki lewat hotfix v1.2.2.
Diperbaiki di v1.3.0: versi diambil dari tag lewat build argument APP_VERSION.

### Konflik merge pada dua file

Dua branch mengubah baris yang sama pada app/main.py dan tests/test_health.py.
Diselesaikan di branch yang masuk belakangan, dengan menggabungkan kedua
perubahan, lalu CI dijalankan ulang sebelum merge.

### Port 5000 ditolak Windows

Aplikasi gagal jalan lokal dengan pesan socket forbidden. Port dipindah ke 8000.

### Aturan proteksi tidak berlaku di repo private

Ruleset tidak ditegakkan pada repository private di akun gratis, sehingga push
langsung ke main lolos. Repo diubah menjadi public untuk latihan, tanpa data
sensitif di dalamnya.

### Teks hasil terminal ikut ter-paste sebagai perintah

Jalankan hanya isi blok perintah. Teks hasil atau kutipan error yang ter-paste
akan dibaca sebagai perintah dan menghasilkan error palsu.

### Tag dibuat sebelum PR di-merge

Tag v1.3.0 sempat dibuat saat PR yang dimaksud belum di-merge, sehingga tag
nempel di commit lama. Tag dihapus lalu dibuat ulang setelah merge, karena
belum ada image atau Release yang terbit darinya. Pelajaran: buat tag hanya
setelah git log memastikan commit yang benar ada di atas main.

## 8. Daftar rilis

- v1.0.0  rilis pertama: endpoint health, tes, dan CI.
- v1.1.0  Docker, CI build container, dan penerbitan image ke GHCR.
- v1.2.0  BERMASALAH: endpoint /info error 500. Hindari versi ini.
- v1.2.1  pembatalan endpoint /info.
- v1.2.2  hotfix: field versi pada /health diperbarui.
- v1.2.3  penerbitan image menunggu persetujuan environment production.
- v1.3.0  versi pada /health diambil otomatis dari tag rilis.

