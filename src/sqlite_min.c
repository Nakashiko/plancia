#include "sqlite_min.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
static uint32_t b2(const uint8_t *p) { return (uint32_t)p[0] << 8 | p[1]; }
static uint32_t b4(const uint8_t *p) { return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3]; }
static uint32_t l4(const uint8_t *p) { return (uint32_t)p[3] << 24 | (uint32_t)p[2] << 16 | (uint32_t)p[1] << 8 | p[0]; }
/* varint: restituisce i byte usati, 0 se il dato finisce prima */
static int vi(const uint8_t *p, const uint8_t *fine, uint64_t *v) {
  uint64_t x = 0;
  for (int i = 0; i < 9; i++) {
    if (p + i >= fine) return 0;
    if (i == 8) { *v = x << 8 | p[8]; return 9; }
    x = x << 7 | (p[i] & 0x7f);
    if (!(p[i] & 0x80)) { *v = x; return i + 1; }
  }
  return 0;
}
static void somma(int be, const uint8_t *p, size_t n, uint32_t s[2]) {
  for (size_t i = 0; i + 8 <= n; i += 8) {
    s[0] += (be ? b4(p + i) : l4(p + i)) + s[1];
    s[1] += (be ? b4(p + i + 4) : l4(p + i + 4)) + s[0];
  }
}
/* Il diario WAL contiene le pagine più recenti: valgono solo quelle confermate e con la somma di controllo giusta. */
static int leggi_wal(Sq *q, const uint8_t *w, size_t n) {
  if (n < 32) return 0;
  uint32_t mg = b4(w), s[2] = {0, 0}; int be = mg & 1;
  if ((mg & ~1u) != 0x377f0682 || b4(w + 8) != q->pagina) return 0;
  somma(be, w, 24, s);
  if (s[0] != b4(w + 24) || s[1] != b4(w + 28)) return 0;
  size_t passo = 24 + (size_t)q->pagina, tot = (n - 32) / passo, buoni = 0; uint32_t mx = q->pagine, ultima = 0;
  for (size_t i = 0; i < tot; i++) {
    const uint8_t *f = w + 32 + i * passo; uint32_t pg = b4(f);
    if (!pg || memcmp(f + 8, w + 16, 8)) break;
    somma(be, f, 8, s); somma(be, f + 24, q->pagina, s);
    if (s[0] != b4(f + 16) || s[1] != b4(f + 20)) break;
    if (b4(f + 4)) { buoni = i + 1; ultima = b4(f + 4); }
  }
  if (!buoni) return 0;
  if (ultima > mx) mx = ultima;
  if ((uint64_t)mx > (uint64_t)q->pagine + tot) return -1;
  if (!(q->copia = calloc((size_t)mx + 1, sizeof *q->copia))) return -1;
  for (size_t i = 0; i < buoni; i++) { size_t o = 32 + i * passo; uint32_t pg = b4(w + o); if (pg <= mx) q->copia[pg] = o + 24; }
  q->pagine = ultima; q->wal = w;
  return 0;
}
int sq_apri(Sq *q, const uint8_t *db, size_t ndb, const uint8_t *wal, size_t nwal) {
  memset(q, 0, sizeof *q);
  if (ndb < 512 || memcmp(db, "SQLite format 3", 16)) return -1;
  q->pagina = b2(db + 16); if (q->pagina == 1) q->pagina = 65536;
  if (q->pagina < 512 || (q->pagina & (q->pagina - 1))) return -1;
  q->utile = q->pagina - db[20];
  if (q->utile < 480 || (b4(db + 56) > 1)) return -1;                       /* solo testo UTF-8 */
  q->db = db; q->ndb = ndb; q->pagine = (uint32_t)(ndb / q->pagina);
  if (wal && leggi_wal(q, wal, nwal)) { sq_chiudi(q); return -1; }
  return 0;
}
void sq_chiudi(Sq *q) { free(q->copia); memset(q, 0, sizeof *q); }
static const uint8_t *pag(Sq *q, uint32_t n) {
  if (!n || n > q->pagine) return NULL;
  if (q->copia && q->copia[n]) return q->wal + q->copia[n];
  if ((uint64_t)n * q->pagina > q->ndb) return NULL;
  return q->db + (size_t)(n - 1) * q->pagina;
}
typedef struct { Sq *q; SqColonne *c; int rowid; SqRiga f; void *ctx; } Giro;
static int record(Giro *g, const uint8_t *p, size_t n, int64_t rowid) {
  static const uint8_t lung[10] = {0, 1, 2, 3, 4, 6, 8, 8, 0, 0};
  const uint8_t *fine = p + n; uint64_t hs, t; int k = vi(p, fine, &hs), nc = 0; SqVal v[SQ_COL];
  if (!k || hs > n || hs < (uint64_t)k) return -1;
  const uint8_t *h = p + k, *hf = p + hs, *d = hf;
  while (h < hf && nc < SQ_COL) {
    if (!(k = vi(h, hf, &t))) return -1;
    h += k; SqVal *x = &v[nc]; memset(x, 0, sizeof *x);
    uint64_t l = t < 10 ? lung[t] : t < 12 ? UINT64_MAX : (t - 12) / 2;
    if (l > (uint64_t)(fine - d)) return -1;
    if (t >= 12) { x->tipo = t & 1 ? SQ_TESTO : SQ_BLOB; x->s = (const char *)d; x->n = (size_t)l; }
    else if (t == 7) { uint64_t b = (uint64_t)b4(d) << 32 | b4(d + 4); memcpy(&x->r, &b, 8); x->tipo = SQ_REALE; }
    else if (t == 8 || t == 9) { x->tipo = SQ_INTERO; x->i = t == 9; }
    else if (t) { uint64_t b = d[0] & 0x80 ? UINT64_MAX : 0; for (uint64_t i = 0; i < l; i++) b = b << 8 | d[i]; x->tipo = SQ_INTERO; x->i = (int64_t)b; }
    d += l; nc++;
  }
  if (g->rowid >= 0 && g->rowid < nc && v[g->rowid].tipo == SQ_NULLO) { v[g->rowid].tipo = SQ_INTERO; v[g->rowid].i = rowid; }
  return g->f(g->ctx, g->c, nc, v) ? 1 : 0;
}
static int foglia(Giro *g, const uint8_t *c, const uint8_t *fine) {
  Sq *q = g->q; uint64_t P, r; int k = vi(c, fine, &P); if (!k) return -1;
  c += k; if (!(k = vi(c, fine, &r))) return -1;
  c += k; uint32_t U = q->utile, X = U - 35;
  if (P <= X) return P > (uint64_t)(fine - c) ? -1 : record(g, c, (size_t)P, (int64_t)r);
  if (P > (uint64_t)q->pagine * q->pagina || P > (64u << 20)) return -1;
  uint32_t M = (U - 12) * 32 / 255 - 23, K = M + (uint32_t)((P - M) % (U - 4)), L = K <= X ? K : M;
  if ((uint64_t)L + 4 > (uint64_t)(fine - c)) return -1;
  uint8_t *b = malloc((size_t)P); if (!b) return -1;
  memcpy(b, c, L); size_t fatti = L; uint32_t o = b4(c + L); int e = -1;
  while (fatti < P) {
    const uint8_t *p = pag(q, o); if (!p || --q->giri < 0) goto via;
    size_t m = U - 4; if (m > P - fatti) m = (size_t)P - fatti;
    memcpy(b + fatti, p + 4, m); fatti += m; o = b4(p);
  }
  e = record(g, b, (size_t)P, (int64_t)r);
via: free(b); return e;
}
static int albero(Giro *g, uint32_t n, int fondo) {
  Sq *q = g->q; const uint8_t *p = pag(q, n); if (!p || fondo > 40 || --q->giri < 0) return -1;
  const uint8_t *h = p + (n == 1 ? 100 : 0), *fine = p + q->utile; int tipo = h[0], dentro = tipo == 5; uint32_t celle = b2(h + 3), e;
  if (tipo != 5 && tipo != 13) return -1;
  const uint8_t *a = h + (dentro ? 12 : 8); if (a + celle * 2 > fine) return -1;
  for (uint32_t i = 0; i < celle; i++) {
    uint32_t o = b2(a + i * 2); if (o + 4 > q->utile) return -1;
    if ((e = (uint32_t)(dentro ? albero(g, b4(p + o), fondo + 1) : foglia(g, p + o, fine)))) return (int)e;
  }
  return dentro ? albero(g, b4(h + 8), fondo + 1) : 0;
}
static int cammina(Sq *q, uint32_t radice, SqColonne *c, int rowid, SqRiga f, void *ctx) {
  Giro g = {q, c, rowid, f, ctx}; q->giri = (long)q->pagine * 2 + 8; int e = albero(&g, radice, 0); return e < 0 ? -1 : 0;
}
/* nomi delle colonne dal testo CREATE TABLE */
static int colonne(const char *s, size_t n, SqColonne *c) {
  const char *f = s + n, *p = memchr(s, '(', n); int liv = 0, rowid = -1; c->n = 0; if (!p) return -2;
  for (const char *i = ++p;; i++) {
    if (i >= f) return -2;
    if (*i == '\'' || *i == '"' || *i == '`') { char k = *i; do i++; while (i < f && *i != k); if (i >= f) return -2; continue; }
    if (*i == '(') { liv++; continue; }
    if (*i == ')' && liv) { liv--; continue; }
    if (*i != ',' && *i != ')') continue;
    if (*i == ',' && liv) continue;
    while (p < i && strchr(" \t\r\n", *p)) p++;
    char nome[48], tipo[96]; size_t k = 0; char ch = 0; if (p < i && strchr("\"`['", *p)) ch = *p == '[' ? ']' : *p, p++;
    while (p < i && (ch ? *p != ch : !strchr(" \t\r\n(", *p))) { if (k < sizeof nome - 1) nome[k++] = *p; p++; }
    nome[k] = 0; if (ch) p++;
    int vincolo = !ch && (!strcasecmp(nome, "PRIMARY") || !strcasecmp(nome, "UNIQUE") || !strcasecmp(nome, "FOREIGN") || !strcasecmp(nome, "CHECK") || !strcasecmp(nome, "CONSTRAINT"));
    if (!vincolo && k) {
      if (c->n >= SQ_COL) return -2;
      for (k = 0; p < i && k < sizeof tipo - 1; p++) if (!strchr(" \t\r\n", *p) || (k && tipo[k - 1] != ' ')) tipo[k++] = strchr("\t\r\n", *p) ? ' ' : *p;
      tipo[k] = 0; if (!strncasecmp(tipo, "INTEGER PRIMARY KEY", 19) && strncasecmp(tipo + 19, " DESC", 5)) rowid = c->n;
      strcpy(c->nome[c->n++], nome);
    }
    if (*i == ')') { for (const char *z = i; z + 7 < f; z++) if (!strncasecmp(z, "WITHOUT", 7)) return -2; return rowid; }
    p = i + 1;
  }
}
typedef struct { const char *nome; uint32_t radice; char *sql; size_t n; void (*f)(void *, const char *); void *ctx; } Capo;
static const SqColonne SCHEMA = {5, {"type", "name", "tbl_name", "rootpage", "sql"}};
static int capo(void *x, const SqColonne *c, int n, const SqVal *v) {
  Capo *k = x; char nome[128]; (void)c;
  if (n < 5 || v[0].tipo != SQ_TESTO || v[0].n != 5 || memcmp(v[0].s, "table", 5) || v[1].tipo != SQ_TESTO || v[1].n >= sizeof nome) return 0;
  memcpy(nome, v[1].s, v[1].n); nome[v[1].n] = 0;
  if (k->f) { k->f(k->ctx, nome); return 0; }
  if (strcmp(nome, k->nome) || v[3].tipo != SQ_INTERO || v[4].tipo != SQ_TESTO) return 0;
  k->radice = (uint32_t)v[3].i; if ((k->sql = malloc(v[4].n + 1))) { memcpy(k->sql, v[4].s, v[4].n); k->sql[k->n = v[4].n] = 0; }
  return 1;
}
int sq_elenco(Sq *q, void (*f)(void *, const char *), void *ctx) { Capo k = {0}; k.f = f; k.ctx = ctx; return cammina(q, 1, (SqColonne *)&SCHEMA, -1, capo, &k); }
int sq_tabella(Sq *q, const char *nome, SqRiga f, void *ctx) {
  Capo k = {0}; k.nome = nome; if (cammina(q, 1, (SqColonne *)&SCHEMA, -1, capo, &k) || !k.sql) { free(k.sql); return -1; }
  SqColonne *c = malloc(sizeof *c); int e = -1, r;
  if (c && (r = colonne(k.sql, k.n, c)) != -2) e = cammina(q, k.radice, c, r, f, ctx);
  free(c); free(k.sql); return e;
}
const SqVal *sq_col(const SqColonne *c, int n, const SqVal *v, const char *nome) {
  static const SqVal nullo; for (int i = 0; i < c->n && i < n; i++) if (!strcasecmp(c->nome[i], nome)) return &v[i]; return &nullo;
}
