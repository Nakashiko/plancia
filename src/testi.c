#include "testi.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
void t_piu(Testo *t, const void *s, size_t n) {
  if (t->rotto) return;
  if (t->n + n + 1 > t->c) { size_t c = (t->n + n + 1) * 2; char *p = realloc(t->s, c); if (!p) { t->rotto = 1; return; } t->s = p; t->c = c; }
  memcpy(t->s + t->n, s, n); t->n += n; t->s[t->n] = 0;
}
static size_t utf8(const uint8_t *p);
int utf8_tutto(const char *s) { for (const uint8_t *p = (const uint8_t *)s; *p;) { size_t n = utf8(p); if (!n) return 0; p += n; } return 1; }
void t_f(Testo *t, const char *f, ...) { char b[1024]; va_list a; va_start(a, f); int n = vsnprintf(b, sizeof b, f, a); va_end(a); if (n < 0 || (size_t)n >= sizeof b) { t->rotto = 1; return; } t_piu(t, b, (size_t)n); }
static size_t utf8(const uint8_t *p) { /* lunghezza di un carattere valido, 0 se non lo è */
  if (p[0] < 0x80) return 1;
  if (p[0] >= 0xc2 && p[0] < 0xe0) return (p[1] & 0xc0) == 0x80 ? 2 : 0;
  if ((p[0] & 0xf0) == 0xe0) return (p[1] & 0xc0) == 0x80 && (p[2] & 0xc0) == 0x80 && !(p[0] == 0xe0 && p[1] < 0xa0) && !(p[0] == 0xed && p[1] > 0x9f) ? 3 : 0;
  if (p[0] >= 0xf0 && p[0] < 0xf5) return (p[1] & 0xc0) == 0x80 && (p[2] & 0xc0) == 0x80 && (p[3] & 0xc0) == 0x80 && !(p[0] == 0xf0 && p[1] < 0x90) && !(p[0] == 0xf4 && p[1] > 0x8f) ? 4 : 0;
  return 0;
}
void t_js(Testo *t, const char *s) {
  t_piu(t, "\"", 1);
  for (const uint8_t *p = (const uint8_t *)s; *p;) {
    size_t n = utf8(p);
    if (!n) { t_piu(t, "\xef\xbf\xbd", 3); p++; }
    else { if (*p < 32 || *p == '"' || *p == '\\' || *p == '<' || *p == 127) t_f(t, "\\u%04x", *p); else t_piu(t, p, n); p += n; }
  }
  t_piu(t, "\"", 1);
}
typedef struct { const char *p, *f; } Js;
static void spazi(Js *j) { while (j->p < j->f && (*j->p == ' ' || *j->p == '\t' || *j->p == '\r' || *j->p == '\n')) j->p++; }
static int es4(Js *j, uint32_t *v) { *v = 0; for (int i = 0; i < 4; i++, j->p++) { if (j->p >= j->f) return 0; char c = *j->p; int d = c >= '0' && c <= '9' ? c - '0' : (c | 32) >= 'a' && (c | 32) <= 'f' ? (c | 32) - 'a' + 10 : -1; if (d < 0) return 0; *v = *v << 4 | (uint32_t)d; } return 1; }
/* legge una stringa; se non ci sta la taglia, mai a metà di un carattere */
static int stringa(Js *j, char *o, size_t max) {
  size_t n = 0; int pieno = 0; if (j->p >= j->f || *j->p != '"') return 0;
  for (j->p++; j->p < j->f;) {
    char c = *j->p++, b[4]; size_t k = 1;
    if (c == '"') { if (max) o[n] = 0; return 1; }
    if (c == '\\') {
      if (j->p >= j->f) return 0;
      c = *j->p++;
      if (c == 'u') {
        uint32_t u, w; if (!es4(j, &u)) return 0;
        if (u >= 0xd800 && u < 0xdc00 && j->f - j->p >= 6 && j->p[0] == '\\' && j->p[1] == 'u') { Js q = *j; q.p += 2; if (es4(&q, &w) && w >= 0xdc00 && w < 0xe000) { u = 0x10000 + ((u - 0xd800) << 10) + (w - 0xdc00); *j = q; } }
        if ((u >= 0xd800 && u < 0xe000) || !u) u = 0xfffd;
        if (u < 0x80) b[0] = (char)u;
        else if (u < 0x800) b[0] = (char)(0xc0 | u >> 6), b[1] = (char)(0x80 | (u & 63)), k = 2;
        else if (u < 0x10000) b[0] = (char)(0xe0 | u >> 12), b[1] = (char)(0x80 | (u >> 6 & 63)), b[2] = (char)(0x80 | (u & 63)), k = 3;
        else b[0] = (char)(0xf0 | u >> 18), b[1] = (char)(0x80 | (u >> 12 & 63)), b[2] = (char)(0x80 | (u >> 6 & 63)), b[3] = (char)(0x80 | (u & 63)), k = 4;
      } else b[0] = c == 'n' ? '\n' : c == 't' ? '\t' : c == 'r' ? '\r' : c == 'b' ? '\b' : c == 'f' ? '\f' : c;
    } else {
      size_t z = j->p < j->f - 3 ? utf8((const uint8_t *)j->p - 1) : 1; b[0] = c;
      for (; k < z; k++) b[k] = *j->p++;
    }
    if (!pieno && max && n + k < max) { memcpy(o + n, b, k); n += k; } else pieno = 1;
  }
  return 0;
}
static int valore(Js *j, const char *const *via, char *o, size_t max, int fondo) { /* 1 trovato, 0 saltato, -1 rotto */
  spazi(j); if (j->p >= j->f || fondo > 64) return -1;
  int qui = via && !*via; char c = *j->p;
  if (c == '"') return stringa(j, qui ? o : NULL, qui ? max : 0) ? qui : -1;
  if (c == '{' || c == '[') {
    if (qui) return -1;
    char fine = c == '{' ? '}' : ']'; j->p++; spazi(j); if (j->p < j->f && *j->p == fine) { j->p++; return 0; }
    for (;;) {
      const char *const *giu = NULL; char k[96]; spazi(j);
      if (c == '{') { if (!stringa(j, k, sizeof k)) return -1; spazi(j); if (j->p >= j->f || *j->p++ != ':') return -1; if (via && !strcmp(k, *via)) giu = via + 1; }
      int r = valore(j, giu, o, max, fondo + 1); if (r) return r;
      spazi(j); if (j->p >= j->f) return -1;
      if (*j->p == fine) { j->p++; return 0; }
      if (*j->p++ != ',') return -1;
    }
  }
  size_t n = 0; while (j->p < j->f && !strchr(",]} \t\r\n", *j->p)) { if (qui && n + 1 < max) o[n++] = *j->p; j->p++; }
  if (qui) o[n] = 0;
  return qui;
}
int json_prendi(const char *b, size_t n, const char *const *via, char *o, size_t max) { Js j = {b, b + n}; if (n > 3 && !memcmp(b, "\xef\xbb\xbf", 3)) j.p += 3; o[0] = 0; if (valore(&j, via, o, max, 0) == 1) return 1; o[0] = 0; return 0; }
static uint32_t l4(const uint8_t *p) { return (uint32_t)p[3] << 24 | (uint32_t)p[2] << 16 | (uint32_t)p[1] << 8 | p[0]; }
int sfo_prendi(const uint8_t *b, size_t n, const char *k, char *o, size_t max) {
  o[0] = 0; if (n < 20 || memcmp(b, "\0PSF", 4)) return 0;
  uint64_t tk = l4(b + 8), td = l4(b + 12); uint32_t q = l4(b + 16); size_t lk = strlen(k) + 1;
  for (uint32_t i = 0; i < q && 20 + (uint64_t)(i + 1) * 16 <= n; i++) {
    const uint8_t *e = b + 20 + i * 16; uint64_t c = tk + (e[0] | e[1] << 8), l = l4(e + 4), d = td + l4(e + 12);
    if (c + lk > n || memcmp(b + c, k, lk)) continue;
    if (d + l > n || e[3] != 2) return 0;
    size_t m = 0; while (m < l && m + 1 < max && b[d + m]) { o[m] = (char)b[d + m]; m++; }
    o[m] = 0; return m > 0;
  }
  return 0;
}
