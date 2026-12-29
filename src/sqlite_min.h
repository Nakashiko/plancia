/* Lettore minimo di file SQLite 3, in sola lettura e da memoria: niente scritture, blocchi o file accessori. */
#ifndef SQLITE_MIN_H
#define SQLITE_MIN_H
#include <stddef.h>
#include <stdint.h>
enum { SQ_NULLO, SQ_INTERO, SQ_REALE, SQ_TESTO, SQ_BLOB };
typedef struct { int tipo; int64_t i; double r; const char *s; size_t n; } SqVal;
typedef struct { const uint8_t *db, *wal; size_t ndb; uint32_t pagina, utile, pagine; size_t *copia; long giri; } Sq;
#define SQ_COL 160
typedef struct { int n; char nome[SQ_COL][48]; } SqColonne;
typedef int (*SqRiga)(void *ctx, const SqColonne *c, int n, const SqVal *v); /* diverso da 0 = basta */
int sq_apri(Sq *q, const uint8_t *db, size_t ndb, const uint8_t *wal, size_t nwal); /* 0 = ok */
void sq_chiudi(Sq *q);
int sq_tabella(Sq *q, const char *nome, SqRiga f, void *ctx);                       /* 0 = letta tutta */
int sq_elenco(Sq *q, void (*f)(void *ctx, const char *nome), void *ctx);
const SqVal *sq_col(const SqColonne *c, int n, const SqVal *v, const char *nome);   /* mai NULL */
#endif
