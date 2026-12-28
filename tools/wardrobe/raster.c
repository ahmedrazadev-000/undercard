// Rasterises triangles in texture space, K numbers per corner. gcc -O3 -march=native -shared -fPIC raster.c -o /tmp/raster.so
#include <math.h>
void raster(const float *uv, const float *ch, const int *F, int nf, int K, int S, float *out, unsigned char *mask) {
  for (int t = 0; t < nf; t++) { const int *f = F + t * 3; float x[3], y[3]; for (int k = 0; k < 3; k++) { x[k] = uv[f[k] * 2] * S - .5f; y[k] = uv[f[k] * 2 + 1] * S - .5f; }
    float x0 = fminf(x[0], fminf(x[1], x[2])), x1 = fmaxf(x[0], fmaxf(x[1], x[2])), y0 = fminf(y[0], fminf(y[1], y[2])), y1 = fmaxf(y[0], fmaxf(y[1], y[2])); if (x1 - x0 > S / 4 || y1 - y0 > S / 4) continue;
    float den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2]); if (fabsf(den) < 1e-9f) continue;
    int a0 = (int)floorf(x0), a1 = (int)ceilf(x1), b0 = (int)floorf(y0), b1 = (int)ceilf(y1); if (a0 < 0) a0 = 0; if (b0 < 0) b0 = 0; if (a1 > S - 1) a1 = S - 1; if (b1 > S - 1) b1 = S - 1; float e = -.6f / fmaxf(1.f, sqrtf(fabsf(den)));
    for (int j = b0; j <= b1; j++) for (int i = a0; i <= a1; i++) { float a = ((y[1] - y[2]) * (i - x[2]) + (x[2] - x[1]) * (j - y[2])) / den, b = ((y[2] - y[0]) * (i - x[2]) + (x[0] - x[2]) * (j - y[2])) / den, c = 1 - a - b; int in = a >= 0 && b >= 0 && c >= 0; if (!in && (a < e || b < e || c < e)) continue; long p = (long)j * S + i; if (!in && mask[p]) continue; if (mask[p] == 2 && in) continue; mask[p] = in ? 2 : 1; for (int k = 0; k < K; k++) out[p * K + k] = a * ch[f[0] * K + k] + b * ch[f[1] * K + k] + c * ch[f[2] * K + k]; } }
}
