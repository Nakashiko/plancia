#include "zip.h"
#include "file.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <zlib.h>
#define PEZZO (1u << 18)
static uint32_t u2(const uint8_t *p) { return p[0] | (uint32_t)p[1] << 8; }
static uint32_t u4(const uint8_t *p) { return u2(p) | u2(p + 2) << 16; }
static int64_t u8(const uint8_t *p) { return (int64_t)((uint64_t)u4(p) | (uint64_t)u4(p + 4) << 32); }
static int leggi(int f, void *b, size_t n, int64_t da) { for (size_t i = 0; i < n;) { ssize_t k = pread(f, (char *)b + i, n - i, (off_t)(da + (int64_t)i)); if (k < 0 && errno == EINTR) continue; if (k <= 0) return 0; i += (size_t)k; } return 1; }
static int nome_buono(char *n, size_t l) { /* le barre di Windows diventano dritte; niente che esca dalla cartella */
  if (memchr(n, 0, l)) return 0;
  for (char *c = n; *c; c++) if (*c == '\\') *c = '/'; else if ((unsigned char)*c < 32 || *c == 127) return 0;
  if (l && n[l - 1] == '/') n[--l] = 0;
  if (!l || l > 700 || n[0] == '/' || (l > 1 && n[1] == ':')) return 0;
  for (char *c = n;;) { size_t k = strcspn(c, "/"); if (!k || k > 255 || (k == 1 && c[0] == '.') || (k == 2 && c[0] == '.' && c[1] == '.')) return 0; if (!c[k]) return 1; c += k + 1; }
}
void zip_chiudi(Zip *z) { free(z->v); free(z->nomi); z->v = NULL; z->nomi = NULL; z->n = 0; }
const char *zip_apri(Zip *z, int f) {
  memset(z, 0, sizeof *z); z->f = f; z->b = lseek(f, 0, SEEK_END); if (z->b < 22) return "zip";
  size_t t = z->b < 65557 ? (size_t)z->b : 65557, i; uint8_t *c = malloc(t), *d = NULL, x[56]; if (!c) return "memoria"; if (!leggi(f, c, t, z->b - (int64_t)t)) { free(c); return "disco"; }
  for (i = t - 22;; i--) { if (u4(c + i) == 0x06054b50 && i + 22 + u2(c + i + 20) == t) break; if (!i) { free(c); return "zip"; } }
  int64_t n = u2(c + i + 10), l = u4(c + i + 12), da = u4(c + i + 16), qui = z->b - (int64_t)t + (int64_t)i; int parti = u2(c + i + 4) && u2(c + i + 4) != 0xffff; free(c); if (parti) return "zip_tipo";
  if (n == 0xffff || l == 0xffffffffLL || da == 0xffffffffLL) { if (qui < 20 || !leggi(f, x, 20, qui - 20) || u4(x) != 0x07064b50) return "zip"; int64_t e = u8(x + 8); if (e < 0 || e > z->b - 56 || !leggi(f, x, 56, e) || u4(x) != 0x06064b50) return "zip"; n = u8(x + 32); l = u8(x + 40); da = u8(x + 48); }
  if (n < 0 || n > 200000 || l < 0 || l > 64 << 20 || da < 0 || da > z->b || l > z->b - da || n * 46 > l) return "zip";
  d = malloc((size_t)l + 1); z->v = calloc((size_t)n + 1, sizeof *z->v); z->nomi = malloc((size_t)l + 1); const char *e = !d || !z->v || !z->nomi ? "memoria" : leggi(f, d, (size_t)l, da) ? NULL : "disco"; char *o = z->nomi;
  for (int64_t p = 0, k = 0; !e && k < n; k++) {
    if (l - p < 46 || u4(d + p) != 0x02014b50) { e = "zip"; break; }
    const uint8_t *h = d + p; size_t a = u2(h + 28), g = u2(h + 30), m = u2(h + 32); if (l - p - 46 < (int64_t)(a + g + m)) { e = "zip"; break; }
    ZVoce *v = z->v + k; v->metodo = (int)u2(h + 10); v->crc = u4(h + 16); v->stretta = u4(h + 20); v->larga = u4(h + 24); v->dove = u4(h + 42); v->n = o; memcpy(o, h + 46, a); o[a] = 0; v->cartella = a && (o[a - 1] == '/' || o[a - 1] == '\\');
    for (size_t j = 0; j + 4 <= g;) { const uint8_t *q = h + 46 + a + j; size_t r = u2(q + 2); if (j + 4 + r > g) break; if (u2(q) == 1) { size_t s = 4; int64_t *w[] = {&v->larga, &v->stretta, &v->dove}; for (int y = 0; y < 3; y++) if (*w[y] == 0xffffffffLL && s + 8 <= 4 + r) { *w[y] = u8(q + s); s += 8; } } j += 4 + r; }
    if (u2(h + 8) & 1) e = "zip_cifrato"; else if (((u4(h + 38) >> 16) & 0170000) == 0120000) e = "collegamento"; else if (!nome_buono(o, a)) e = "zip_nomi"; else if (v->larga < 0 || v->stretta < 0 || v->dove < 0 || v->dove > z->b || v->stretta > z->b - v->dove) e = "zip"; else if (!v->cartella && v->metodo && v->metodo != 8) e = "zip_tipo";
    o += a + 1; p += (int64_t)(46 + a + g + m); z->n = (int)k + 1;
  }
  free(d); if (e) zip_chiudi(z);
  return e;
}
const char *zip_estrai(const Zip *z, const ZVoce *v, int g, uint8_t *m, volatile int *basta, volatile int64_t *fatti) {
  uint8_t h[30]; if (!leggi(z->f, h, 30, v->dove) || u4(h) != 0x04034b50) return "zip"; int64_t da = v->dove + 30 + u2(h + 26) + u2(h + 28), resta = v->stretta, fuori = 0; if (da > z->b || resta > z->b - da) return "zip";
  uint8_t *a = malloc(PEZZO * 2), *b = a + PEZZO; if (!a) return "memoria"; z_stream s = {0}; if (v->metodo && inflateInit2(&s, -15) != Z_OK) { free(a); return "memoria"; }
  uint32_t c = (uint32_t)crc32(0, NULL, 0); const char *e = NULL; int fine = !v->metodo && !resta;
  while (!e && !fine) {
    if (*basta) { e = "fermato"; break; }
    size_t k; const uint8_t *p = b;
    if (!v->metodo) { k = resta < PEZZO ? (size_t)resta : PEZZO; if (!leggi(z->f, b, k, da)) { e = "disco"; break; } da += (int64_t)k; resta -= (int64_t)k; fine = !resta; }
    else {
      if (!s.avail_in && resta) { size_t q = resta < PEZZO ? (size_t)resta : PEZZO; if (!leggi(z->f, a, q, da)) { e = "disco"; break; } da += (int64_t)q; resta -= (int64_t)q; s.next_in = a; s.avail_in = (uInt)q; }
      s.next_out = b; s.avail_out = PEZZO; int r = inflate(&s, Z_NO_FLUSH); k = PEZZO - s.avail_out; if (r == Z_STREAM_END) fine = 1; else if (r != Z_OK || (!k && !s.avail_in && !resta)) { e = "zip"; break; }
    }
    if (fuori + (int64_t)k > v->larga) { e = "zip"; break; } /* più di quanto dichiara: si ferma qui */
    c = (uint32_t)crc32(c, p, (uInt)k);
    if (g < 0) memcpy(m + fuori, p, k); else for (size_t i = 0; i < k && !e;) { ssize_t w = write(g, p + i, k - i); if (w < 0 && errno == EINTR) continue; if (w <= 0) e = perche(w ? errno : ENOSPC); else i += (size_t)w; }
    fuori += (int64_t)k; if (fatti) *fatti += (int64_t)k;
  }
  if (v->metodo) inflateEnd(&s);
  free(a); return e ? e : fuori != v->larga || c != v->crc ? "zip" : NULL;
}
