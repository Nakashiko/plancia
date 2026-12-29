/* stampa una tabella come righe tipo:valore, per confrontarla con il vero SQLite */
#include "../src/sqlite_min.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint8_t *file(const char *p, size_t *n) { FILE *f = fopen(p, "rb"); *n = 0; if (!f) return NULL; fseek(f, 0, SEEK_END); *n = (size_t)ftell(f); rewind(f); uint8_t *b = malloc(*n + 1); if (fread(b, 1, *n, f) != *n) *n = 0; fclose(f); return b; }
static int riga(void *x, const SqColonne *c, int n, const SqVal *v) {
  (void)x; for (int i = 0; i < c->n; i++) { const SqVal *k = sq_col(c, n, v, c->nome[i]); if (i) putchar('|');
    if (k->tipo == SQ_INTERO) printf("i%lld", (long long)k->i); else if (k->tipo == SQ_REALE) printf("r%.17g", k->r); else if (k->tipo == SQ_NULLO) printf("n");
    else { putchar(k->tipo == SQ_TESTO ? 't' : 'b'); for (size_t j = 0; j < k->n; j++) printf("%02x", (uint8_t)k->s[j]); } }
  putchar('\n'); return 0; }
static void nome(void *x, const char *n) { (void)x; printf("T %s\n", n); }
int main(int a, char **v) { size_t n, w = 0; uint8_t *d = file(v[1], &n), *l = file(v[2], &w); Sq q; int e = 9; if (d && !sq_apri(&q, d, n, l, w)) { e = a > 3 ? sq_tabella(&q, v[3], riga, NULL) : sq_elenco(&q, nome, NULL); sq_chiudi(&q); } free(d); free(l); return e ? 3 : 0; }
