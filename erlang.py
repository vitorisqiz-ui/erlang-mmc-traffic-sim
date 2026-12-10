"""Rumus analitik teori antrean / rekayasa trafik.

Notasi:
  lam = laju kedatangan (panggilan atau paket per detik)
  mu  = laju layanan per server (1 / rata-rata waktu layanan)
  c   = jumlah server / kanal
  A   = beban tawaran (offered load) dalam Erlang = lam / mu
  rho = utilisasi per server = A / c  (untuk sistem antrean harus < 1)
"""


def erlang_b(c: int, A: float) -> float:
    """Probabilitas blocking Erlang-B (sistem rugi, tanpa antrean), M/M/c/c.

    Dihitung dengan rekursi yang stabil secara numerik:
        B(0) = 1,   B(k) = A*B(k-1) / (k + A*B(k-1))
    """
    B = 1.0
    for k in range(1, c + 1):
        B = A * B / (k + A * B)
    return B


def erlang_c(c: int, A: float) -> float:
    """Probabilitas sebuah kedatangan harus menunggu (Erlang-C), M/M/c, A < c.

    Memakai hubungan dengan Erlang-B:  C = B / (1 - rho * (1 - B)).
    """
    if A >= c:
        raise ValueError("Erlang-C butuh A < c (utilisasi < 1), kalau tidak antrean tak stabil.")
    B = erlang_b(c, A)
    rho = A / c
    return B / (1 - rho * (1 - B))


def carried_traffic(c: int, A: float) -> float:
    """Trafik yang benar-benar terlayani (Erlang): A * (1 - B)."""
    return A * (1 - erlang_b(c, A))


def trunking_efficiency(c: int, A: float) -> float:
    """Efisiensi trunking = trafik terlayani per kanal = A*(1-B)/c."""
    return carried_traffic(c, A) / c


def min_channels_for_gos(A: float, gos: float) -> int:
    """Jumlah kanal minimum agar blocking <= gos (grade of service)."""
    c = 1
    while erlang_b(c, A) > gos:
        c += 1
    return c


def mmc_metrics(lam: float, mu: float, c: int) -> dict:
    """Metrik antrean M/M/c (Erlang-C): Pw, Wq, W, Lq, L, rho, Wq_mu."""
    A = lam / mu
    rho = A / c
    Pw = erlang_c(c, A)
    Wq = Pw / (c * mu - lam)       # rata-rata waktu tunggu di antrean
    W = Wq + 1 / mu                # rata-rata waktu di sistem
    Lq = lam * Wq                  # Hukum Little: panjang antrean rata-rata
    L = lam * W                    # jumlah rata-rata di sistem
    return {"rho": rho, "Pw": Pw, "Wq": Wq, "W": W, "Lq": Lq, "L": L, "Wq_mu": Wq * mu}


def normalized_wq(c: int, rho: float) -> float:
    """Waktu tunggu ternormalisasi Wq * mu = Pw / (c * (1 - rho)) untuk rho < 1."""
    if not (0.0 < rho < 1.0):
        raise ValueError("Utilisasi rho harus berada di interval (0, 1).")
    Pw = erlang_c(c, c * rho)
    return Pw / (c * (1.0 - rho))


def max_rho_for_wq_ratio(c: int, target_ratio: float, tol: float = 1e-9, max_iter: int = 100) -> float:
    """Cari utilisasi maksimum rho in (0, 1) agar Wq * mu <= target_ratio memakai bisection.

    Karena Wq * mu = C(c, c*rho) / (c*(1 - rho)) monoton naik ketat terhadap rho
    dari 0 (rho -> 0+) menuju tak hingga (rho -> 1-), bisection dijamin konvergen.
    """
    if target_ratio <= 0.0:
        raise ValueError("target_ratio harus > 0.")
    lo, hi = 0.0, 1.0 - 1e-12
    # Pastikan batas atas memang melampaui target_ratio
    while normalized_wq(c, hi) < target_ratio:
        hi = 1.0 - (1.0 - hi) * 0.5
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        if normalized_wq(c, mid) <= target_ratio:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return lo


if __name__ == "__main__":
    # Uji cepat dengan nilai yang bisa dicek manual / tabel Erlang standar.
    assert abs(erlang_b(1, 1.0) - 0.5) < 1e-12          # B(1,1) = 1/2
    assert abs(erlang_b(15, 10.0) - 0.0365) < 5e-4      # tabel Erlang-B: 15 kanal, 10 E ~ 3.65 %
    m = mmc_metrics(lam=0.5, mu=1.0, c=1)               # M/M/1 dengan rho = 0.5
    assert abs(m["Pw"] - 0.5) < 1e-12                   # P(menunggu) = rho
    assert abs(m["Wq"] - 0.5 / (1.0 - 0.5)) < 1e-12     # Wq = rho / (mu - lam) = 1
    assert abs(m["Lq"] - 0.5) < 1e-12                   # Lq = rho^2/(1-rho) = 0.5
    assert abs(m["Wq_mu"] - 1.0) < 1e-12                # Wq * mu = 1.0
    # Uji bisection pada c=1: solusi tertutup Wq*mu = rho/(1-rho) <= k => rho_maks = k/(1+k)
    for k in (1.0, 2.0, 5.0):
        assert abs(max_rho_for_wq_ratio(1, k) - (k / (1.0 + k))) < 1e-7
    print("Semua uji rumus lulus.")
