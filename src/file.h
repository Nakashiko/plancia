/* Quello che il gestore file (file.c) e lo scambio con telefono e PC (scambio.c) hanno in comune. */
#ifndef FILE_H
#define FILE_H
#include "lettore.h"
#include <sys/stat.h>
#include <time.h>
#define LUNGO 1024
#define MAX_SCELTI 200 /* quanti file o cartelle insieme */
#define MAX_NOMI (64 << 10)
#define MARGINE(p) (!strncmp(p, "/data", 5) ? 500LL << 20 : 4LL << 20) /* quanto lascio libero: sul disco interno serve anche alla PS5 */
typedef struct { char da[LUNGO], a[LUNGO]; int64_t byte; int rinomina; } Voce; /* rinomina: resta sullo stesso disco, non serve copiare */
typedef struct { Origine o[256]; int n; } Origini; /* da dove vengono le app installate. n < 0: non si sa */
typedef const char *(*Visita)(const char *p, const struct stat *s, int dove, void *x); /* dove: 0 file, 1 entra, 2 esce */
const char *perche(int e);
int muovi(const char *da, const char *a); /* come rename, ma se il sistema dice "occupato" riprova per qualche secondo */
int dice(Testo *o, int stato, const char *e);
int uguale(const char *p, const char *q);
int pulita(const char *p);
int zona(const char *p, size_t *l);
int servizio(const char *p);
int montato(const char *p, size_t l);                      /* l = quanto è lunga la radice, da zona() */
Origini *leggi_origini(void);
void voce(Testo *o, const char *v, int c, int64_t b, int parz, int64_t t, int scrivi, const Origini *og);
int filo(void *(*f)(void *)); void filo_fine(void);        /* un filo che alla chiusura si aspetta. 0 = partito */
const char *cartella_ok(const char *p);                    /* ci si può mettere qualcosa dentro? NULL = sì */
const char *prendi_ok(const char *p);                      /* si può leggere per copiarla o scaricarla? NULL = sì */
int nome_ok(const char *n);
int torna(const char *n);
const char *percorri(const char *p, Visita f, void *x, volatile int *basta, int tollera, int *saltati);
const char *togli(const char *p, const struct stat *s, int dove, void *x);
const char *appoggio(const char *dest, char *o, size_t m, const char *nome); /* crea, vuota, la cartella d'appoggio sul disco di dest */
int appoggio_via(const char *dest, char *o, size_t m, const char *nome);     /* solo il suo percorso vero */
void dimentica(void);
int campo(const char *b, const char *k, char *o, size_t m);
int unisci(char o[LUNGO], const char *su, const char *n);
int c_e(const char *p);
int presa(const Voce *v, int k, const char *p);
int doppione(char o[LUNGO], const char *su, const char *n, const Voce *v, int k);
int a_caso(char o[33]);                                    /* 32 cifre esadecimali a caso. 0 = fatto */
/* un file in arrivo e un lavoro sui file non stanno insieme */
int ricevo_prendi(void); int ricevo_tocca(void); void ricevo_lascia(void); int chiudo(void);
/* guarda.c */
int guarda_servi(const char *verbo, const char *corpo, const char *via, Testo *o); /* 0 = non è roba sua */
void guarda_ferma(void); void guarda_fine(void);
/* scambio.c */
int scambio_servi(const char *verbo, const char *corpo, const char *via, Testo *o); /* 0 = non è roba sua */
void scambio_pulisci(const char *disco);
void scambio_chiudi(void);
/* prendi.c */
int prendi_servi(const char *verbo, const char *corpo, const char *via, Testo *o); /* 0 = non è roba sua */
void prendi_pulisci(const char *disco);
int nuova_servi(const char *corpo, int padrone, Testo *o);                    /* c'è una Plancia più nuova? padrone: la TV, o chi ha il codice */
const char *j_vuoti(const char *p); const char *j_salta(const char *p);      /* leggere un JSON già controllato da chi lo manda */
const char *j_chiave(const char *o, const char *k); int j_testo(const char *o, const char *k, char *b, size_t m);
char *scarica_testo(const char *u, size_t max, const char **e, int *stato, size_t *n); /* con uno zero in fondo */
/* negozio.c */
int negozio_elenco(Testo *o);
char *negozio_scheda(const char *id, const char **e);
void negozio_fine(void);
int firma_ok(const uint8_t chiave[32], const uint8_t firma[64], const void *m, size_t n); /* firma.c */
/* monta.c */
extern volatile int64_t MONTA_FATTI, MONTA_TUTTI;
const char *monta_dove(const char *id, char o[LUNGO], int *agg);
int monta_aperta(const char *id);
const char *monta(int f, const char *id, const char *lavoro, volatile int *basta);
void monta_ripara(const char *id, const char *lavoro);
#endif
