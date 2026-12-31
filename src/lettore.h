/* Lettura della console: solo lettura, un file alla volta. Nessun nome o numero di un gioco sta nel codice. */
#ifndef LETTORE_H
#define LETTORE_H
#include "testi.h"
#include <stdint.h>
#define MAX_TITOLI 1024
typedef struct {
  char id[10], nome[200], en[200], ver[16], uri[300], ultima[11], creata[11], pezzi[2][256]; /* pezzi: cartella dati (homebrew), cartella delle immagini */
  char prima[16]; int64_t dal, al; /* la versione di prima; l'ultima volta che l'ho vista e la prima volta che ho visto quella di adesso */
  int64_t interni, esterni, agg[2], dlc[2], ris, secondi; char modo; /* ris: lo spazio che la PS5 tiene da parte per i dati dell'app, gia' dentro interni; agg, dlc: la parte in aggiornamenti separati e in contenuti aggiuntivi, sul disco interno e sugli esterni */ int misurato, parziale, hb, suEsterno, icona, sfondo;
} Titolo;
#define MAX_PROG 200
/* un programma di Payload Manager: da dove viene (r catalogo, l caricato a mano, m il gestore stesso) e dove ho letto la versione (c scheda, f file, n nome del file) */
typedef struct { char file[160], posto[100], nome[100], id[64], segno[64], ver[40], app[10], da, letta; int corre, vecchia; int64_t data; } Programma; /* posto: la sua cartella; app: il codice dell'app che installa, se è un installatore; corre: 1 sì, 0 no, 2 non si può dire; data: quando è cambiato il suo file; vecchia: è partito prima di allora */
#define MAX_ERRORI 400
#define MAX_AVVIO 64
typedef struct { char c[12], id[10], fw[8], n[160]; int64_t t; } Errore; /* codice, titolo, firmware di allora, nome del gioco, quando */
typedef struct { char posto[100], nome[100], da; int corre, manca; } Avvio;  /* un programma dell'avvio automatico; manca: è in elenco ma il file non c'è */
typedef struct { Titolo *t; Programma *p; int np; int n; int64_t libero, totale, letti; int conto, db, misura, riquadro; char fw[12]; uint32_t fwn; int servizi[3];
  Errore *e; int ne, errori_letti; int64_t errori_data; Avvio a[MAX_AVVIO]; int na, avvio_letto, avvio_spento, avvio_attesa; char indirizzo[32]; } Console;
#define VERSIONE "0.22"
extern char RADICE[512];                                   /* vuota sulla console; una cartella finta sul PC */
uint8_t *leggi_file(const char *via, size_t max, size_t *n); /* dentro RADICE */
void leggi_console(Console *c);                            /* tutto tranne i pesi */
void leggi_programmi(Console *c);                          /* li apre in sola lettura per cercarvi la versione dichiarata */
int leggi_vivo(Console *c);                                /* quello che cambia da solo: programmi in funzione ed errori. 1 = il file di un programma è cambiato: va riletto tutto */
void versioni_ricorda(Console *c);                         /* annota le versioni in /data/plancia/versioni, per sapere quando cambiano */
int si_riavvia(const char *posto);                         /* il nome del suo processo è noto, e la copia nuova chiude da sola quella di prima */
int nati(const char *posto, int64_t *t, int max);          /* quando sono partite le sue copie in funzione; -1 = non si sa */
void leggi_porte(Console *c);
void diagnosi_json(const Console *c, Testo *t);
void misura_titolo(Console *c, int i, volatile int *basta);
void console_json(const Console *c, Testo *t);
void console_libera(Console *c);
int64_t libero_ora(void);                                  /* byte liberi sul disco interno, adesso */
void versione(const char *s, char *o, size_t m);          /* "01.003.001" -> "1.3.1" */
int titolo_presente(const char *id);                       /* ha ancora la sua cartella tra gli installati? */
void notifica(const char *testo);                          /* un avviso sulla TV */
void rileggi(void);
extern int64_t NATO;                                       /* quando è partita questa Plancia: così la pagina capisce se risponde un'altra */
void riguarda(void);                                       /* solo i programmi in funzione, subito */
extern int SM_PORTA;                                       /* ShadowMountPlus */
int rimuovi_chiedi(const char *id, int sulla_tv, Testo *o);
int rimuovi_conferma(const char *id, const char *codice, Testo *o);
int rimuovi_attiva(void);
int nuovo_codice(char o[8]);                               /* sei cifre a caso. 0 = fatto */
/* file.c */
typedef struct { char id[10], via[512]; } Origine;
int percorso(char *o, size_t m, const char *p);            /* il percorso vero, dentro RADICE */
int origini(Origine *o, int max);                          /* da quali cartelle o immagini nascono le app installate, adesso; -1 = non si sa */
void titoli_passati(void (*f)(void *x, const char *id, const char *nome), void *x); /* app rimosse: quelle di cui resta la scheda e quelle tolte da Plancia */
void ricorda_rimossa(const char *id, const char *nome);
int spazio_disco(const char *vero, int64_t *libero, int64_t *totale); /* prende un percorso vero. 1 = come lo conta la PS5, 0 = come lo conta il disco, -1 = non letto */
int spazio_fisico(const char *vero, int64_t *libero, int64_t *totale); /* sempre quello del disco: serve a misurare quanto si è liberato */
int spazio_ps5(int64_t *libero, int64_t *totale);          /* riquadro.c: lo spazio interno come nelle Impostazioni. 0 = letto */
void file_titoli(const Console *c);
int file_attivo(void);
int file_servi(const char *verbo, const char *corpo, const char *chiave, int sulla_tv, Testo *o); /* lo stato HTTP */
int guarda_immagine(const char *corpo, const char *chiave, int sulla_tv, Testo *o, const char **tipo); /* guarda.c: lo stato HTTP; tipo = NULL se la risposta è un JSON */
int file_chiave(const char *chiave);                        /* è una chiave data col codice della TV? */
void file_chiudi(void);
int domanda(int porta, const char *verbo, const char *via, const char *extra, const char *corpo, char **o, size_t *n, int secondi); /* a un altro programma della console: lo stato HTTP, -1 = non risponde */
int consegna_file(int porta, const char *via, const char *extra, int f, int64_t b, int secondi);
extern int PM_PORTA;                                       /* Payload Manager */
/* prendi.c */
void prendi_avvia(void);                                   /* riprende la coda di prima */
void prendi_chiudi(void);
/* scambio.c */
int scambio_pezzo(int s, const char *id, int64_t da, int64_t lungo, const char *primo, size_t np, Testo *o); /* legge il corpo da sé; lo stato HTTP */
const char *scambio_manda(int s, const char *id, const char *range, const char *se, int solo); /* NULL = ha già risposto */
void rimuovi_json(Testo *o);
int riquadro_presente(void);                               /* il riquadro in Contenuti multimediali c'è già? */
int riquadro_crea(void);                                   /* lo crea. 0 = fatto */
int riquadro_prima_volta(void);                            /* al primo avvio lo crea; se è stato tolto apposta non lo rimette */
int pagina_apri(int porta);                                /* apre Plancia nel browser della console */
#endif
