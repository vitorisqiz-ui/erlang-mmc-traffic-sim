"""Jalankan semua eksperimen dan simpan tabel (CSV) serta grafik (PNG) ke folder results/.

Pemakaian:
    python run_experiments.py            # penuh (beberapa menit)
    python run_experiments.py --quick    # cepat untuk uji coba
Butuh:  pip install numpy matplotlib

PENTING - PARAMETER ADALAH ASUMSI:
Nilai di blok "PARAMETER" di bawah adalah contoh yang masuk akal, BUKAN data resmi.
Di naskah kamu harus membenarkannya dengan referensi (mis. durasi panggilan rata-rata,
waktu layanan paket) atau menyebutnya jelas sebagai asumsi skenario.
"""
import argparse
import csv
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from erlang import (erlang_b, erlang_c, carried_traffic, trunking_efficiency,
                    min_channels_for_gos, mmc_metrics, max_rho_for_wq_ratio)
from simulate import sim_loss, sim_queue, mean_ci95

# ------------------------------ PARAMETER (asumsi) ------------------------------
# Skenario A - seluler (panggilan suara, sistem rugi / Erlang-B)
HOLD_TIME_S = 120.0                 # rata-rata durasi panggilan: 120 detik
MU_A = 1.0 / HOLD_TIME_S
LOADS_A = [5.0, 10.0, 15.0]         # beban tawaran dalam Erlang
GOS = 0.02                          # target blocking 2 %

# Skenario B - gateway IoT (paket, sistem antrean / Erlang-C)
SERVICE_TIME_S = 0.02               # waktu layanan 20 ms per paket
MU_B = 1.0 / SERVICE_TIME_S         # 50 paket/detik per server
SERVERS_B = [1, 2, 4]
RHOS_B = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]

# Panduan dimensioning analitik (bisection): rho maksimum per c agar Wq <= k * (1/mu)
DIM_SERVERS = [1, 2, 4, 8]
DIM_RATIOS = [1.0, 2.0, 5.0]
# --------------------------------------------------------------------------------


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def _fmt_id_tick(x, _pos):
    """Format angka sumbu linear memakai koma desimal bahasa Indonesia (tanpa .0 untuk bilangan bulat)."""
    if abs(x - round(x)) < 1e-9:
        return f"{int(round(x))}"
    return f"{x:g}".replace(".", ",")


def apply_id_ticks(ax, x=False, y=False):
    fmt = FuncFormatter(_fmt_id_tick)
    if x:
        ax.xaxis.set_major_formatter(fmt)
    if y:
        ax.yaxis.set_major_formatter(fmt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="simulasi singkat untuk uji coba")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()
    n, reps = (20000, 3) if args.quick else (100000, 10)
    os.makedirs(args.out, exist_ok=True)
    print(f"Simulasi: {n} kedatangan x {reps} replikasi per titik")

    # ===== Tabel 1: Erlang-B, analitik vs simulasi =====
    rows1, fig_data = [], {}
    for A in LOADS_A:
        lam = A * MU_A
        c_list = list(range(int(A * 0.6), int(A * 2.0) + 1, max(1, int(A / 5))))
        xs, ana, simm, cis = [], [], [], []
        for c in c_list:
            pb = erlang_b(c, A)
            vals = [sim_loss(lam, MU_A, c, n, seed=1000 * c + r) for r in range(reps)]
            m, h = mean_ci95(vals)
            rows1.append([A, c, f"{pb:.5f}", f"{m:.5f}", f"{h:.5f}", f"{abs(pb - m):.5f}"])
            xs.append(c); ana.append(pb); simm.append(m); cis.append(h)
        fig_data[A] = (xs, ana, simm, cis)
    write_csv(f"{args.out}/tabel1_erlangB_analitik_vs_simulasi.csv",
              ["A_Erlang", "c_kanal", "Pb_analitik", "Pb_simulasi", "CI95_setengah", "selisih_abs"], rows1)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for A, (xs, ana, simm, cis) in fig_data.items():
        line, = ax.plot(xs, ana, "-", label=f"Analitik A={A:g} E")
        ax.errorbar(xs, simm, yerr=cis, fmt="o", ms=4, capsize=2, color=line.get_color())
    ax.errorbar([], [], yerr=[], fmt="o", ms=4, capsize=2, color="0.35", label="Simulasi (CI 95%)")
    ax.set_yscale("log"); ax.set_xlabel("Jumlah kanal (c)"); ax.set_ylabel("Probabilitas blocking $P_b$")
    apply_id_ticks(ax, x=True, y=False)
    ax.legend(); ax.grid(True, which="both", alpha=.3); fig.tight_layout()
    fig.savefig(f"{args.out}/grafik1_erlangB_blocking.png", dpi=300); plt.close(fig)

    # ===== Tabel 2: Efisiensi trunking pada target GoS =====
    rows2 = []
    for A in [2, 5, 10, 20, 30, 50]:
        c = min_channels_for_gos(A, GOS)
        rows2.append([A, c, f"{erlang_b(c, A):.5f}", f"{carried_traffic(c, A):.3f}",
                      f"{trunking_efficiency(c, A):.4f}"])
    write_csv(f"{args.out}/tabel2_efisiensi_trunking.csv",
              ["A_Erlang", "c_minimum", "Pb", "trafik_terlayani_E", "efisiensi_trunking"], rows2)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot([r[0] for r in rows2], [float(r[4]) for r in rows2], "s-")
    ax.set_xlabel("Beban tawaran A (Erlang)"); ax.set_ylabel("Efisiensi trunking")
    apply_id_ticks(ax, x=True, y=True)
    ax.grid(True, alpha=.3); fig.tight_layout()
    fig.savefig(f"{args.out}/grafik2_efisiensi_trunking.png", dpi=300); plt.close(fig)

    # ===== Tabel 3: Erlang-C / M/M/c, analitik vs simulasi =====
    rows3, curves = [], {}
    pw_in_ci, wq_in_ci = 0, 0
    for c in SERVERS_B:
        pw_a, wq_a, wq_s, wq_h = [], [], [], []
        for rho in RHOS_B:
            lam = rho * c * MU_B
            met = mmc_metrics(lam, MU_B, c)
            pw_list, wq_list = [], []
            for r in range(reps):
                pw, wq = sim_queue(lam, MU_B, c, n, seed=7000 + 100 * c + r)
                pw_list.append(pw); wq_list.append(wq)
            pw_m, pw_half = mean_ci95(pw_list)
            wq_m, wq_half = mean_ci95(wq_list)
            if abs(met["Pw"] - pw_m) <= pw_half:
                pw_in_ci += 1
            if abs(met["Wq"] - wq_m) <= wq_half:
                wq_in_ci += 1
            rows3.append([c, rho, f"{met['Pw']:.5f}", f"{pw_m:.5f}", f"{pw_half:.5f}",
                          f"{met['Wq'] * 1000:.4f}", f"{wq_m * 1000:.4f}", f"{wq_half * 1000:.4f}",
                          f"{met['Lq']:.5f}"])
            pw_a.append(met["Pw"]); wq_a.append(met["Wq"] * 1000)
            wq_s.append(wq_m * 1000); wq_h.append(wq_half * 1000)
        curves[c] = (pw_a, wq_a, wq_s, wq_h)
    write_csv(f"{args.out}/tabel3_erlangC_analitik_vs_simulasi.csv",
              ["c_server", "rho", "Pw_analitik", "Pw_simulasi", "Pw_CI95",
               "Wq_analitik_ms", "Wq_simulasi_ms", "Wq_CI95_ms", "Lq_analitik"], rows3)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for c, (pw_a, wq_a, wq_s, wq_h) in curves.items():
        line, = ax.plot(RHOS_B, wq_a, "-", label=f"Analitik c={c}")
        ax.errorbar(RHOS_B, wq_s, yerr=wq_h, fmt="o", ms=4, capsize=2, color=line.get_color())
    ax.errorbar([], [], yerr=[], fmt="o", ms=4, capsize=2, color="0.35", label="Simulasi (CI 95%)")
    ax.set_yscale("log"); ax.set_xlabel("Utilisasi $\\rho$"); ax.set_ylabel("Waktu tunggu rata-rata $W_q$ (ms)")
    apply_id_ticks(ax, x=True, y=False)
    ax.legend(); ax.grid(True, which="both", alpha=.3); fig.tight_layout()
    fig.savefig(f"{args.out}/grafik3_erlangC_waktu_tunggu.png", dpi=300); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for c, (pw_a, *_rest) in curves.items():
        ax.plot(RHOS_B, pw_a, "o-", ms=4, label=f"c={c}")
    ax.set_xlabel("Utilisasi $\\rho$"); ax.set_ylabel("Probabilitas menunggu $P_w$")
    apply_id_ticks(ax, x=True, y=True)
    ax.legend(); ax.grid(True, alpha=.3); fig.tight_layout()
    fig.savefig(f"{args.out}/grafik4_erlangC_probabilitas_menunggu.png", dpi=300); plt.close(fig)

    # ===== Tabel 4: trade-off Erlang-B vs Erlang-C pada A dan c yang sama =====
    rows4 = []
    c_cmp = 10
    for A in [5, 6, 7, 8, 9]:
        rows4.append([c_cmp, A, f"{A / c_cmp:.2f}", f"{erlang_b(c_cmp, A):.5f}",
                      f"{erlang_c(c_cmp, A):.5f}"])
    write_csv(f"{args.out}/tabel4_tradeoff_erlangB_vs_erlangC.csv",
              ["c", "A_Erlang", "rho", "Pb_ErlangB_tolak", "Pw_ErlangC_menunggu"], rows4)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    As = [r[1] for r in rows4]
    ax.plot(As, [float(r[3]) for r in rows4], "o-", label="Erlang-B: ditolak ($P_b$)")
    ax.plot(As, [float(r[4]) for r in rows4], "s-", label="Erlang-C: menunggu ($P_w$)")
    ax.set_yscale("log"); ax.set_xlabel(f"Beban tawaran A (Erlang), c={c_cmp}")
    ax.set_ylabel("Probabilitas")
    apply_id_ticks(ax, x=True, y=False)
    ax.legend(); ax.grid(True, which="both", alpha=.3); fig.tight_layout()
    fig.savefig(f"{args.out}/grafik5_tradeoff_B_vs_C.png", dpi=300); plt.close(fig)

    # ===== Tabel 5: panduan dimensioning analitik (bisection) =====
    rows5 = []
    for c in DIM_SERVERS:
        rhos_max = [f"{max_rho_for_wq_ratio(c, k):.4f}" for k in DIM_RATIOS]
        rows5.append([c, *rhos_max])
    write_csv(f"{args.out}/tabel5_dimensioning_rho_maks.csv",
              ["c_server", "rho_maks_1x", "rho_maks_2x", "rho_maks_5x"], rows5)

    # ===== Ringkasan kecocokan analitik vs simulasi =====
    e1 = max(float(r[5]) for r in rows1)
    e3 = max(abs(float(r[2]) - float(r[3])) for r in rows3)
    print(f"Selisih maks |analitik - simulasi|: Pb = {e1:.5f}, Pw = {e3:.5f}")
    print(f"Cakupan CI 95% Erlang-C (18 titik): Pw = {pw_in_ci}/18, Wq = {wq_in_ci}/18")
    print(f"Selesai. Lihat folder '{args.out}/'.")


if __name__ == "__main__":
    main()
