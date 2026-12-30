/* Testi: memoria che cresce, JSON in uscita, JSON e PARAM.SFO in entrata. */
#ifndef TESTI_H
#define TESTI_H
#include <stddef.h>
#include <stdint.h>
typedef struct { char *s; size_t n, c; int rotto; } Testo;
void t_piu(Testo *t, const void *s, size_t n);
void t_f(Testo *t, const char *f, ...) __attribute__((format(printf, 2, 3)));
void t_js(Testo *t, const char *s);                       /* stringa JSON, virgolette comprese */
int utf8_tutto(const char *s);                            /* è tutto UTF-8 valido? */
/* cerca un valore lungo il percorso di chiavi (finisce con NULL): 1 = trovato. I numeri arrivano come testo. */
int json_prendi(const char *b, size_t n, const char *const *via, char *out, size_t max);
int sfo_prendi(const uint8_t *b, size_t n, const char *chiave, char *out, size_t max);
#endif
