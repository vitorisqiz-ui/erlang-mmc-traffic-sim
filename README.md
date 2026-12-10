# Komparasi Model Erlang-B dan M/M/c untuk Dimensioning Seluler dan Gateway IoT dengan Simulasi Discrete-Event

Repositori kode dan data eksperimen pendukung naskah artikel ilmiah:

> **Judul:** Komparasi Model Erlang-B dan $M/M/c$ untuk *Dimensioning* Seluler dan *Gateway* IoT dengan Simulasi *Discrete-Event*  
> **Penulis:** Vito Risqi Zaidaan, Ichwan Nul Ichsan*, dan Galura Muhammad Suranegara  
> **Afiliasi:** Program Studi S1 Sistem Telekomunikasi, Kampus UPI di Purwakarta, Universitas Pendidikan Indonesia  
> **Target Jurnal:** *Transmisi: Jurnal Ilmiah Teknik Elektro* (Universitas Diponegoro)

---

## Struktur Repositori

```text
.
├── erlang.py            # Fungsi analitik Erlang-B rekursif, Erlang-C / M/M/c, Wq*mu, bisection dimensioning, & uji unit
├── simulate.py          # Simulator discrete-event (DES) berbasis heapq dan numpy + perhitungan CI 95% (ddof=1)
├── run_experiments.py   # Skrip eksekusi 4 eksperimen (A1, A2, B, C), tabel dimensioning, dan grafik 300 DPI
├── requirements.txt     # Dependensi Python
└── results/
    ├── tabel1_erlangB_analitik_vs_simulasi.csv
    ├── tabel2_efisiensi_trunking.csv
    ├── tabel3_erlangC_analitik_vs_simulasi.csv
    ├── tabel4_tradeoff_erlangB_vs_erlangC.csv
    ├── tabel5_dimensioning_rho_maks.csv
    ├── grafik1_erlangB_blocking.png
    ├── grafik2_efisiensi_trunking.png
    ├── grafik3_erlangC_waktu_tunggu.png
    ├── grafik4_erlangC_probabilitas_menunggu.png
    └── grafik5_tradeoff_B_vs_C.png
```

---

## Lingkungan Pengujian

Seluruh eksperimen pada naskah dijalankan dan diverifikasi pada:
- **Python** 3.11.3
- **NumPy** 2.4.6
- **Matplotlib** 3.11.2

---

## Cara Mereproduksi Hasil

1. Instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```
2. Jalankan uji unit rumus analitik & *bisection* (harus menampilkan `Semua uji rumus lulus.`):
   ```bash
   python erlang.py
   ```
3. Jalankan seluruh eksperimen penuh ($100.000$ kedatangan $\times 10$ replikasi per titik, *warm-up* 10%, *seed* deterministik):
   ```bash
   python run_experiments.py
   ```
   *(Untuk uji coba cepat dengan kedatangan lebih sedikit: `python run_experiments.py --quick`)*

Seluruh berkas CSV dan grafik PNG (300 DPI) akan dihasilkan ulang secara deterministik di direktori `results/`.
