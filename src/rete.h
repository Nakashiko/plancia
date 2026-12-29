/* Scaricare da Internet: solo https, e solo da siti con un certificato valido. */
#ifndef RETE_H
#define RETE_H
#include <stddef.h>
#include <stdint.h>
typedef struct Rete Rete;
typedef struct { int stato; int pagina; int64_t lungo, da, tutto; char segno[160], nome[512], sito[256]; } Risposta; /* pagina: è una pagina da leggere, non un file; lungo: byte in arrivo, tutto: il file intero (-1 = non lo dice); segno: riconosce la stessa versione del file; sito: chi l'ha dato davvero */
/* segue i rinvii. da > 0: chiede di riprendere da lì, se il file è ancora quello di "segno". NULL = errore in e */
Rete *rete_apri(const char *url, int64_t da, const char *segno, volatile int *basta, Risposta *r, const char **e);
long rete_leggi(Rete *x, void *b, size_t n);               /* 0 = finito e completo, -1 = caduta o fermata */
void rete_chiudi(Rete *x);
const char *rete_url(const char *url);                     /* NULL = si può chiedere */
void rete_fine(void);                                      /* alla chiusura del modulo */
#ifdef PC
extern const char *RETE_DEVIA, *RETE_RADICE;               /* prove: tutti i siti sono qui (indirizzo:porta), e un certificato in più di cui fidarsi */
extern const char *NEGOZIO_CHIAVE;            /* la chiave di un catalogo finto */
#endif
#endif
