"""Simulasi discrete-event sederhana untuk memvalidasi rumus Erlang.

Dua sistem, keduanya dengan kedatangan Poisson dan waktu layanan eksponensial:
  - sim_loss : M/M/c/c  (ada c kanal, kalau penuh panggilan DITOLAK)  -> Erlang-B
  - sim_queue: M/M/c    (ada c server, kalau penuh MENUNGGU, FCFS)    -> Erlang-C

Tidak butuh library simulasi; cukup numpy dan heap dari Python.
Satu "event" = satu kedatangan. Heap menyimpan waktu kapan server selesai.
"""
import heapq
import numpy as np


def _arrivals(lam, mu, n, rng):
    arrival = np.cumsum(rng.exponential(1.0 / lam, n))
    service = rng.exponential(1.0 / mu, n)
    return arrival, service


def sim_loss(lam, mu, c, n, seed, warmup=0.1):
    """Kembalikan estimasi probabilitas blocking (M/M/c/c)."""
    rng = np.random.default_rng(seed)
    arrival, service = _arrivals(lam, mu, n, rng)
    busy = []            # heap waktu selesai layanan dari kanal yang sedang terpakai
    blocked = counted = 0
    start = int(n * warmup)   # buang data awal supaya sistem sudah "stabil"
    for i in range(n):
        t = arrival[i]
        while busy and busy[0] <= t:      # kanal yang sudah selesai dibebaskan
            heapq.heappop(busy)
        full = len(busy) >= c
        if not full:
            heapq.heappush(busy, t + service[i])
        if i >= start:
            counted += 1
            blocked += full
    return blocked / counted


def sim_queue(lam, mu, c, n, seed, warmup=0.1):
    """Kembalikan (Pw, Wq) hasil simulasi M/M/c dengan disiplin FCFS."""
    rng = np.random.default_rng(seed)
    arrival, service = _arrivals(lam, mu, n, rng)
    free_at = [0.0] * c   # heap: kapan masing-masing server bebas
    heapq.heapify(free_at)
    start = int(n * warmup)
    waited = 0
    total_wait = 0.0
    counted = 0
    for i in range(n):
        t = arrival[i]
        s = heapq.heappop(free_at)        # server yang paling cepat bebas
        begin = max(s, t)                 # mulai dilayani
        wait = begin - t
        heapq.heappush(free_at, begin + service[i])
        if i >= start:
            counted += 1
            total_wait += wait
            waited += wait > 1e-12
    return waited / counted, total_wait / counted


# Nilai kritis t (dua sisi, 95 %) untuk R replikasi -> derajat bebas R-1
_T95 = {3: 4.303, 5: 2.776, 10: 2.262, 20: 2.093, 30: 2.045}


def mean_ci95(values):
    """Rata-rata dan setengah lebar interval kepercayaan 95 % dari replikasi."""
    v = np.asarray(values, dtype=float)
    r = len(v)
    t = _T95.get(r, 1.96)
    half = t * v.std(ddof=1) / np.sqrt(r) if r > 1 else float("nan")
    return v.mean(), half
