/* Controllo di una firma Ed25519 (RFC 8032). Serve al catalogo delle app: dice se l'elenco l'ha pubblicato davvero chi lo cura. Solo verifica: qui non ci sono segreti.
   L'aritmetica segue TweetNaCl (di dominio pubblico); SHA-512 è quello di Mbed TLS. */
#include "file.h"
#include <string.h>
#include <mbedtls/sha512.h>
typedef int64_t gf[16];
static const gf G1 = {1}, D = {0x78a3, 0x1359, 0x4dca, 0x75eb, 0xd8ab, 0x4141, 0x0a4d, 0x0070, 0xe898, 0x7779, 0x4079, 0x8cc7, 0xfe73, 0x2b6f, 0x6cee, 0x5203},
  D2 = {0xf159, 0x26b2, 0x9b94, 0xebd6, 0xb156, 0x8283, 0x149a, 0x00e0, 0xd130, 0xeef3, 0x80f2, 0x198e, 0xfce7, 0x56df, 0xd9dc, 0x2406},
  X = {0xd51a, 0x8f25, 0x2d60, 0xc956, 0xa7b2, 0x9525, 0xc760, 0x692c, 0xdc5c, 0xfdd6, 0xe231, 0xc0a4, 0x53fe, 0xcd6e, 0x36d3, 0x2169},
  Y = {0x6658, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666},
  I = {0xa0b0, 0x4a0e, 0x1b27, 0xc4ee, 0xe478, 0xad2f, 0x1806, 0x2f43, 0xd7a7, 0x3dfb, 0x0099, 0x2b4d, 0xdf0b, 0x4fc1, 0x2480, 0x2b83};
static const uint8_t L[32] = {0xed, 0xd3, 0xf5, 0x5c, 0x1a, 0x63, 0x12, 0x58, 0xd6, 0x9c, 0xf7, 0xa2, 0xde, 0xf9, 0xde, 0x14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x10};
static void copia(gf o, const gf a) { memcpy(o, a, sizeof(gf)); }
static void riporta(gf o) { for (int i = 0; i < 16; i++) { o[i] += 65536; int64_t c = o[i] >> 16; o[i] -= c * 65536; if (i < 15) o[i + 1] += c - 1; else o[0] += 38 * (c - 1); } }
static void scambia(gf p, gf q, int b) { int64_t c = ~((int64_t)b - 1); for (int i = 0; i < 16; i++) { int64_t t = c & (p[i] ^ q[i]); p[i] ^= t; q[i] ^= t; } }
static void impacca(uint8_t *o, const gf n) {
  gf m, t; copia(t, n); riporta(t); riporta(t); riporta(t);
  for (int j = 0; j < 2; j++) { m[0] = t[0] - 0xffed; for (int i = 1; i < 15; i++) { m[i] = t[i] - 0xffff - ((m[i - 1] >> 16) & 1); m[i - 1] &= 0xffff; } m[15] = t[15] - 0x7fff - ((m[14] >> 16) & 1); int b = (int)((m[15] >> 16) & 1); m[14] &= 0xffff; scambia(t, m, 1 - b); }
  for (int i = 0; i < 16; i++) { o[2 * i] = (uint8_t)(t[i] & 0xff); o[2 * i + 1] = (uint8_t)(t[i] >> 8); }
}
static int diversi(const gf a, const gf b) { uint8_t c[32], d[32]; impacca(c, a); impacca(d, b); return memcmp(c, d, 32) != 0; }
static int dispari(const gf a) { uint8_t d[32]; impacca(d, a); return d[0] & 1; }
static void somma(gf o, const gf a, const gf b) { for (int i = 0; i < 16; i++) o[i] = a[i] + b[i]; }
static void meno(gf o, const gf a, const gf b) { for (int i = 0; i < 16; i++) o[i] = a[i] - b[i]; }
static void per(gf o, const gf a, const gf b) { int64_t t[31] = {0}; for (int i = 0; i < 16; i++) for (int j = 0; j < 16; j++) t[i + j] += a[i] * b[j]; for (int i = 0; i < 15; i++) t[i] += 38 * t[i + 16]; for (int i = 0; i < 16; i++) o[i] = t[i]; riporta(o); riporta(o); }
static void inverso(gf o, const gf i) { gf c; copia(c, i); for (int a = 253; a >= 0; a--) { per(c, c, c); if (a != 2 && a != 4) per(c, c, i); } copia(o, c); }
static void quasi(gf o, const gf i) { gf c; copia(c, i); for (int a = 250; a >= 0; a--) { per(c, c, c); if (a != 1) per(c, c, i); } copia(o, c); }
static void aggiungi(gf p[4], gf q[4]) {
  gf a, b, c, d, t, e, f, g, h; meno(a, p[1], p[0]); meno(t, q[1], q[0]); per(a, a, t); somma(b, p[0], p[1]); somma(t, q[0], q[1]); per(b, b, t); per(c, p[3], q[3]); per(c, c, D2); per(d, p[2], q[2]); somma(d, d, d);
  meno(e, b, a); meno(f, d, c); somma(g, d, c); somma(h, b, a); per(p[0], e, f); per(p[1], h, g); per(p[2], g, f); per(p[3], e, h);
}
static void volte(gf p[4], gf q[4], const uint8_t *s) { memset(p, 0, 4 * sizeof(gf)); p[1][0] = p[2][0] = 1; for (int i = 255; i >= 0; i--) { int b = (s[i / 8] >> (i & 7)) & 1; for (int k = 0; k < 4; k++) scambia(p[k], q[k], b); aggiungi(q, p); aggiungi(p, p); for (int k = 0; k < 4; k++) scambia(p[k], q[k], b); } }
static int apri_meno(gf r[4], const uint8_t p[32]) { /* il punto della chiave, cambiato di segno */
  gf t, c, num, den, d2, d4, d6; copia(r[2], G1); for (int i = 0; i < 16; i++) r[1][i] = p[2 * i] + ((int64_t)p[2 * i + 1] << 8);
  r[1][15] &= 0x7fff; per(num, r[1], r[1]); per(den, num, D); meno(num, num, r[2]); somma(den, r[2], den); per(d2, den, den); per(d4, d2, d2); per(d6, d4, d2); per(t, d6, num); per(t, t, den); quasi(t, t); per(t, t, num); per(t, t, den); per(t, t, den); per(r[0], t, den);
  per(c, r[0], r[0]); per(c, c, den); if (diversi(c, num)) per(r[0], r[0], I);
  per(c, r[0], r[0]); per(c, c, den); if (diversi(c, num)) return -1;
  if (dispari(r[0]) == (p[31] >> 7)) { gf z = {0}; meno(r[0], z, r[0]); }
  per(r[3], r[0], r[1]); return 0;
}
static void riduci(uint8_t r[32], const uint8_t h[64]) {
  int64_t x[64], c; int j; for (int i = 0; i < 64; i++) x[i] = h[i];
  for (int i = 63; i >= 32; i--) { c = 0; for (j = i - 32; j < i - 12; j++) { x[j] += c - 16 * x[i] * L[j - (i - 32)]; c = (x[j] + 128) >> 8; x[j] -= c * 256; } x[j] += c; x[i] = 0; }
  c = 0; for (j = 0; j < 32; j++) { x[j] += c - (x[31] >> 4) * L[j]; c = x[j] >> 8; x[j] &= 255; }
  for (j = 0; j < 32; j++) x[j] -= c * L[j];
  for (int i = 0; i < 32; i++) { x[i + 1] += x[i] >> 8; r[i] = (uint8_t)(x[i] & 255); }
}
int firma_ok(const uint8_t chiave[32], const uint8_t firma[64], const void *m, size_t n) {
  for (int i = 31;; i--) { if (firma[32 + i] < L[i]) break; if (firma[32 + i] > L[i] || !i) return 0; } /* la seconda metà deve stare sotto l'ordine del gruppo: ogni firma ha una forma sola */
  gf p[4], q[4]; uint8_t h[64], k[32], t[32]; if (apri_meno(q, chiave)) return 0;
  mbedtls_sha512_context c; mbedtls_sha512_init(&c); int e = mbedtls_sha512_starts(&c, 0) || mbedtls_sha512_update(&c, firma, 32) || mbedtls_sha512_update(&c, chiave, 32) || mbedtls_sha512_update(&c, m, n) || mbedtls_sha512_finish(&c, h); mbedtls_sha512_free(&c); if (e) return 0;
  riduci(k, h); volte(p, q, k); gf b[4]; copia(b[0], X); copia(b[1], Y); copia(b[2], G1); per(b[3], X, Y); volte(q, b, firma + 32); aggiungi(p, q);
  gf z, x, y; inverso(z, p[2]); per(x, p[0], z); per(y, p[1], z); impacca(t, y); t[31] ^= (uint8_t)(dispari(x) << 7); return !memcmp(t, firma, 32);
}
