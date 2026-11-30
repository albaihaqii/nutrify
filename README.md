<div align="center">

# Nutrify

**Sistem Monitoring Kekurangan Nutrisi Pakcoy Hidroponik NFT Menggunakan Algoritma Decision Tree C4.5 Berbasis Webcam dan Sensor pH, EC, serta Suhu Air Terintegrasi dengan Website**

<br />

![Python](https://img.shields.io/badge/Python-3.10-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-API-000000?style=flat-square&logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?style=flat-square&logo=typescript&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8-4479A1?style=flat-square&logo=mysql&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-PlatformIO-E7352C?style=flat-square&logo=espressif&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-171717?style=flat-square)

[Frontend](frontend/README.md) · [Backend](backend/README.md) · [Machine Learning](ml/README.md) · [Firmware](firmware/sensor-node/README.md) · [Docs](docs/Architecture.md)

</div>

<br />

Nutrify memantau kondisi tanaman pakcoy pada sistem hidroponik NFT. Webcam mengamati daun dan
mengklasifikasikannya ke tiga kelas (normal, defisiensi nitrogen, defisiensi besi) dengan
Decision Tree C4.5. Sensor pH, EC, dan suhu air membaca kondisi larutan nutrisi. Keduanya
ditampilkan pada satu Dashboard web beserta saran perawatan.

Tugas akhir mahasiswa D4 Teknik Informatika, Politeknik Negeri Jember.
Dosen pembimbing: Wahyu Pebrianto, S.Tr.Kom., M.T.

---

## Tentang Proyek

Defisiensi nutrisi pada tanaman hidroponik baru terlihat setelah daun berubah warna, dan
pemeriksaan manual menuntut petani hadir secara rutin. Nutrify menggabungkan dua sumber data
agar kondisi tanaman dapat dipantau dari jarak jauh.

| Sumber data       | Perangkat              | Yang dibaca                                  |
| ----------------- | ---------------------- | -------------------------------------------- |
| Citra daun        | Webcam USB             | Kelas tiap lubang tanam                      |
| Kondisi larutan   | ESP32 dan 3 sensor     | pH, EC (dari TDS), dan suhu air              |

> Nutrify hanya **memberi saran**. Sistem tidak mengendalikan pompa atau dosing secara otomatis.

---

## Fitur

| Fitur                  | Keterangan                                                                                              |
| ---------------------- | ------------------------------------------------------------------------------------------------------- |
| **Klasifikasi daun**   | Bingkai webcam dibagi menjadi 6 lubang tanam (3×2), tiap area dipotong, diproses, lalu diklasifikasi    |
| **Stabilizer**         | Hasil dihaluskan (jendela 3 bingkai, minimal 2 suara) agar label tidak berkedip                         |
| **Sensor**             | ESP32 membaca pH, TDS/EC, dan suhu, menampilkannya di LCD 16×2, lalu mengirim ke API tiap 5 detik       |
| **Dashboard**          | Kondisi terkini, grafik kondisi harian, Live camera, History, dan Alerts                                |
| **Advisor**            | Saran perawatan dari Gemini. Bila tidak tersedia atau jawabannya tidak valid, dipakai aturan (rule-based) |
| **Models**             | Pohon C4.5 dan perbandingannya dengan SVM, Naive Bayes, dan Random Forest                               |
| **Dataset**            | Pelabelan manual pengamatan dan ekspor untuk pelatihan ulang                                            |
| **Devices & Settings** | Kunci API perangkat, ambang batas sensor, interval analisis, dan kalibrasi area (ROI) kamera            |
| **Role**               | `admin` dapat mengubah pengaturan dan data. `viewer` hanya dapat melihat                                |

---

## Arsitektur

```mermaid
flowchart LR
    CAM["Webcam USB"] --> WORKER["Vision worker<br/>ROI, preprocessing, C4.5"]
    WORKER --> DB[("MySQL")]
    ESP["ESP32<br/>pH, EC, suhu"] -- "HTTP POST<br/>X-API-Key" --> API["Flask API<br/>:5000"]
    API <--> DB
    WORKER -. "analysis.json" .-> API
    WEB["Web app React<br/>:5173"] -- "REST dan MJPEG" --> API
    API --> LLM["Gemini<br/>fallback: rules"]
```

Webcam hanya dibuka oleh vision worker, sehingga API dan worker berjalan sebagai dua proses
terpisah. Penjelasan lengkap ada di [docs/Architecture.md](docs/Architecture.md).

---

## Model Klasifikasi

**Fitur (9):** `Mean_R`, `Mean_G`, `Mean_B`, `Lab_L`, `Lab_a`, `Lab_b`, `Lab_a_std`,
`Lab_b_std`, `Yellow_frac`.

**Preprocessing:** resize 256×256, blur, konversi ke Lab, segmentasi Otsu pada kanal b, lalu
operasi morfologi.

**Dataset:** 309 baris dari 129 kelompok foto sumber. Data dibagi per foto sumber agar potongan
dari foto yang sama tidak muncul di data latih dan uji sekaligus.

Hasil pada 103 baris data uji dan 40 foto eksternal:

| Model             | Akurasi | Macro F1 | Akurasi eksternal |
| ----------------- | ------- | -------- | ----------------- |
| **C4.5 (utama)**  | 0,699   | 0,706    | 0,575             |
| SVM               | 0,767   | 0,773    | 0,500             |
| Naive Bayes       | 0,718   | 0,722    | 0,375             |
| Random Forest     | 0,777   | 0,784    | 0,450             |

- Recall kelas defisiensi besi pada C4.5 baru 0,479, sehingga kelas ini masih sering salah.
- Selisih akurasi Random Forest terhadap C4.5 adalah +0,078 dengan selang kepercayaan 95%
  [−0,12; +0,28]. Selang tersebut mencakup nol, jadi selisihnya belum dapat dipastikan.
- Aturan pemilihan model belum seluruhnya terpenuhi dan ambangnya belum dikonfirmasi dengan
  dosen pembimbing. C4.5 tetap menjadi model aktif (`c45-0.2.0`) sampai ada keputusan.

Rincian ada di [ml/README.md](ml/README.md) dan [docs/ML.md](docs/ML.md).

---

## Teknologi

| Bagian     | Teknologi                                                                                  |
| ---------- | ------------------------------------------------------------------------------------------ |
| Web        | React 19, TypeScript, Vite, Tailwind CSS 4, shadcn/ui, TanStack Router, Query, dan Table   |
| API        | Flask, SQLAlchemy, Flask-Migrate, Flask-JWT-Extended, Pydantic                             |
| Database   | MySQL (PyMySQL)                                                                            |
| Vision     | OpenCV, NumPy, SciPy                                                                       |
| Model      | scikit-learn dan implementasi C4.5 sendiri (`ml/src/c45.py`)                               |
| Advisor    | Gemini (REST API) dengan rule-based fallback                                               |
| Hardware   | ESP32 DevKit, sensor pH, sensor TDS, DS18B20, LCD I2C 16×2, PlatformIO (framework Arduino) |

---

## Dokumentasi

Dokumen teknis ditulis dalam bahasa Inggris.

| Dokumen                                  | Isi                                     |
| ---------------------------------------- | --------------------------------------- |
| [PRD](docs/PRD.md)                       | Kebutuhan produk                        |
| [Architecture](docs/Architecture.md)     | Arsitektur dan alur data                |
| [API](docs/API.md)                       | Kontrak endpoint                        |
| [Schema](docs/Schema.md)                 | Skema database                          |
| [Rules](docs/Rules.md)                   | Aturan saran dan ambang batas           |
| [ML](docs/ML.md)                         | Dataset, fitur, dan evaluasi model      |
| [Domain](docs/Domain.md)                 | Pengetahuan domain pakcoy dan hidroponik |
| [Hardware](docs/Hardware.md)             | Perangkat keras                         |
| [DataCollection](docs/DataCollection.md) | Prosedur pengambilan data               |
| [Design](docs/Design.md)                 | Desain antarmuka                        |
| [Roadmap](docs/Roadmap.md)               | Rencana pengerjaan                      |
| [ADR](docs/adr/README.md)                | Catatan keputusan arsitektur            |

---

## Status dan Keterbatasan

- Performa C4.5 pada foto eksternal (0,575) lebih rendah dari data uji (0,699), jadi hasil di
  kondisi kebun sebenarnya perlu diuji lebih lanjut.
- Pemilihan model akhir (C4.5 atau Random Forest) menunggu keputusan dosen pembimbing.
- Firmware belum memiliki RTC dan tidak menyimpan data saat Wi-Fi terputus.
- Modul pH mengeluarkan tegangan di atas 3,3 V pada pH di bawah sekitar 3,5, sehingga pembacaan
  di bawah itu tidak andal.
- Batas suhu bawaan (18–26 °C) belum divalidasi dan dapat diubah di halaman Settings.
- Konsensus antarmodel tersedia tetapi nonaktif secara bawaan.

---

## Tim Pengembang

Mahasiswa **D4 Teknik Informatika, Politeknik Negeri Jember**. Kelompok 4 (Yahut Genk).

| Nama                   | NIM       |
| ---------------------- | --------- |
| Zio Vallentino Gunawan | E41241132 |
| Faiq Raihan Albaihaqi  | E41241011 |
| Hilmi Madani           | E41241083 |
| Lisa Rahmawati Putri   | E41241120 |

---

## Lisensi

[MIT](LICENSE). Antarmuka web dibangun di atas [shadcn-admin](https://github.com/satnaing/shadcn-admin)
karya Sat Naing (MIT), atribusinya ada di [frontend/LICENSE](frontend/LICENSE).