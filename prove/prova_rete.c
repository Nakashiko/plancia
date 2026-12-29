/* prova di src/rete.c dalla riga di comando: <url> [da] [segno] [quanti byte e poi basta]. Scrive una riga con la risposta e il controllo dei byte. */
#include "rete.h"
#include "lettore.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <zlib.h>
int main(int n, char **v) {
  RETE_DEVIA = getenv("DEVIA"); RETE_RADICE = getenv("RADICE_PROVA"); if (n < 2) return 2;
  static char b[1 << 16]; Risposta r; const char *e; volatile int basta = 0; int64_t tot = 0, max = n > 4 ? atoll(v[4]) : INT64_MAX; uLong c = 0; struct timespec a, z; clock_gettime(CLOCK_MONOTONIC, &a);
  Rete *x = rete_apri(v[1], n > 2 ? atoll(v[2]) : 0, n > 3 ? v[3] : NULL, &basta, &r, &e); long k = -9; while (x && tot < max && (k = rete_leggi(x, b, sizeof b)) > 0) tot += k, c = crc32(c, (Bytef *)b, (uInt)k); rete_chiudi(x); clock_gettime(CLOCK_MONOTONIC, &z);
  printf("%s|%d|%lld|%lld|%lld|%s|%s|%s|%lld|%ld|%08lx|%.2f\n", e ? e : "ok", r.stato, (long long)r.lungo, (long long)r.da, (long long)r.tutto, r.segno, r.nome, r.sito, (long long)tot, k, c, (double)(z.tv_sec - a.tv_sec) + (double)(z.tv_nsec - a.tv_nsec) / 1e9); return 0;
}
