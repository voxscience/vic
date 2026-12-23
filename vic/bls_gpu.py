"""Box least squares on the GPU (CuPy). One CUDA block per trial frequency.

Each block phase-folds all points into shared-memory bins, then slides boxes of every
physically plausible duration for that period (from the star's density) and keeps the best
delta-chi2 for a transit-like dip. Statistic: dchi2 = (sum w y)^2 / (sum w * (1 - sum w / W))."""
import numpy as np, cupy as cp
from .config import SWITCHES

_SRC = r"""
extern "C" __global__
void bls(const float* t, const float* y, const float* w, const int n,
         const double* freqs, const int* nbins, const int* dlo, const int* dhi, const float W,
         float* out_p, int* out_s, int* out_d)
{
    extern __shared__ float sm[];
    __shared__ float rb[256]; __shared__ int rs[256]; __shared__ int rd[256];
    const int fi = blockIdx.x;
    const int nb = nbins[fi];
    float* sw = sm; float* swy = sm + nb;
    for (int b = threadIdx.x; b < nb; b += blockDim.x) { sw[b] = 0.f; swy[b] = 0.f; }
    __syncthreads();
    const float ff = (float)freqs[fi];
    for (int i = threadIdx.x; i < n; i += blockDim.x) {
        float ph = t[i] * ff; ph -= floorf(ph);
        int b = (int)(ph * nb); if (b >= nb) b = nb - 1; if (b < 0) b = 0;
        atomicAdd(&sw[b], w[i]); atomicAdd(&swy[b], w[i] * y[i]);
    }
    __syncthreads();
    float best = 0.f; int bs = 0, bd = 0;
    const int chunk = (nb + blockDim.x - 1) / blockDim.x;
    const int s0 = threadIdx.x * chunk;
    const int s1 = min(nb, s0 + chunk);
    if (s0 < nb) {
        int d = dlo[fi];
        const int dmax = dhi[fi];
        while (d <= dmax) {
            float a = 0.f, c = 0.f;
            for (int k = 0; k < d; k++) { int b = (s0 + k) % nb; a += sw[b]; c += swy[b]; }
            for (int s = s0; s < s1; s++) {
                if (c < 0.f && a > 0.f) {
                    float r = a / W;
                    if (r < 0.98f) { float p = c * c / (a * (1.f - r)); if (p > best) { best = p; bs = s; bd = d; } }
                }
                int bo = s % nb; int bi = (s + d) % nb;
                a += sw[bi] - sw[bo]; c += swy[bi] - swy[bo];
            }
            int nd = (int)(d * 1.2f); d = nd > d ? nd : d + 1;
        }
    }
    rb[threadIdx.x] = best; rs[threadIdx.x] = bs; rd[threadIdx.x] = bd;
    __syncthreads();
    for (int st = blockDim.x / 2; st > 0; st >>= 1) {
        if (threadIdx.x < st && rb[threadIdx.x + st] > rb[threadIdx.x]) {
            rb[threadIdx.x] = rb[threadIdx.x + st]; rs[threadIdx.x] = rs[threadIdx.x + st]; rd[threadIdx.x] = rd[threadIdx.x + st];
        }
        __syncthreads();
    }
    if (threadIdx.x == 0) { out_p[fi] = rb[0]; out_s[fi] = rs[0]; out_d[fi] = rd[0]; }
}
"""
_kernel = cp.RawKernel(_SRC, "bls")
NBMAX = 4096

def central_duration_d(P, rho):
    """Central-transit duration (days) for a circular orbit around a star of density rho (solar)."""
    return 13.0 / 24.0 * (P / 365.25) ** (1 / 3) * rho ** (-1 / 3)

def duration_range(P, rho):
    dc = central_duration_d(P, rho)
    if SWITCHES.get("wide_duration"): return np.clip(0.5 * dc, 0.5 / 24, 10 / 24), np.clip(2.0 * dc, 1.0 / 24, 10 / 24)
    return np.clip(0.3 * dc, 0.5 / 24, 7.5 / 24), np.clip(1.6 * dc, 1.0 / 24, 7.5 / 24)

def freq_grid(baseline, rho, pmin, pmax, oversample):
    """Step df = Dmin(f) * f / (baseline * oversample): phase drift across the baseline stays
    below 1/oversample of the shortest plausible transit. Built by inverting the step count k(f)."""
    fine = np.geomspace(1.0 / pmax, 1.0 / pmin, 200001)
    step = duration_range(1 / fine, rho)[0] * fine / (baseline * oversample)
    k = np.concatenate([[0.0], np.cumsum(np.diff(fine) * 0.5 * (1 / step[1:] + 1 / step[:-1]))])
    return np.interp(np.arange(0, k[-1]), k, fine)

def search(t, y, w, rho, pmin, pmax, oversample=3):
    """Return dict of arrays: freq, power (dchi2), start bin, duration bins, nbins."""
    baseline = t.max() - t.min()
    pmax = min(pmax, baseline / 1.5)
    freqs = freq_grid(baseline, rho, pmin, pmax, oversample)
    if len(freqs) > 3_000_000:   # very long baselines on tiny stars: thin the grid rather than stall
        freqs = freq_grid(baseline, rho, pmin, pmax, oversample * 3_000_000 / len(freqs))
    P = 1 / freqs
    dlo_d, dhi_d = duration_range(P, rho)
    nb = np.minimum(NBMAX, np.ceil(3 * P / dlo_d)).astype(np.int32)
    nb = np.maximum(nb, 16)
    dlo = np.maximum(1, np.round(dlo_d / P * nb)).astype(np.int32)
    dhi = np.maximum(dlo, np.round(dhi_d / P * nb)).astype(np.int32)
    tm = t.mean()
    tg = cp.asarray((t - tm).astype(np.float32)); yg = cp.asarray(y.astype(np.float32))
    wg = cp.asarray(w.astype(np.float32)); W = np.float32(w.sum())
    n = np.int32(len(t))
    power = np.empty(len(freqs), np.float32); st = np.empty(len(freqs), np.int32); du = np.empty(len(freqs), np.int32)
    CH = 32768
    for i in range(0, len(freqs), CH):
        sl = slice(i, i + CH); m = len(freqs[sl])
        fg = cp.asarray(freqs[sl]); nbg = cp.asarray(nb[sl]); dlg = cp.asarray(dlo[sl]); dhg = cp.asarray(dhi[sl])
        op = cp.empty(m, cp.float32); os_ = cp.empty(m, cp.int32); od = cp.empty(m, cp.int32)
        shmem = int(2 * nb[sl].max() * 4)
        _kernel((m,), (256,), (tg, yg, wg, n, fg, nbg, dlg, dhg, W, op, os_, od), shared_mem=shmem)
        power[sl] = op.get(); st[sl] = os_.get(); du[sl] = od.get()
    return dict(freq=freqs, power=power, start=st, dur=du, nb=nb, tmean=tm)

def sturges(snr):
    """SDE after subtracting a trend: medians in ceil(1 + log2 n) equal bins of trial frequency (Sturges), interpolated."""
    n = len(snr); k = int(np.ceil(1 + np.log2(max(n, 2)))); e = np.linspace(0, n, k + 1).astype(int); use = [(a, b) for a, b in zip(e[:-1], e[1:]) if b > a]
    x = np.arange(n); r = snr - np.interp(x, [(a + b) / 2 for a, b in use], [np.median(snr[a:b]) for a, b in use])
    return r / max(1.4826 * float(np.median(np.abs(r - np.median(r)))), 1e-6)

def sde(power):
    """Signal detection efficiency of SNR=sqrt(power) after removing the slow trend with frequency."""
    snr = np.sqrt(np.maximum(power, 0)).astype(np.float64)
    n = len(snr)
    if SWITCHES.get("sturges_detrend"): return snr, sturges(snr)
    nblk = int(np.clip(n // 2000, 8, 400))           # block medians, then interpolate: O(n)
    edges = np.linspace(0, n, nblk + 1).astype(int)
    centers, med, mad = [], [], []
    for a, b in zip(edges[:-1], edges[1:]):
        if b <= a: continue
        seg = snr[a:b]; m = np.median(seg)
        centers.append((a + b) / 2); med.append(m); mad.append(1.4826 * np.median(np.abs(seg - m)))
    x = np.arange(n)
    m = np.interp(x, centers, med); s = np.interp(x, centers, mad)
    return snr, (snr - m) / np.maximum(s, 1e-6)
