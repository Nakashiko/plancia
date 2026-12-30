/* Cercare per nome nelle sottocartelle e guardare testi e immagini senza scaricarli. Non scrive niente.
   La ricerca legge solo i nomi, non segue i collegamenti e non cambia disco. Si legge soltanto quello che si può anche scaricare (prendi_ok): /data e i dischi collegati, mai file di sistema, account, licenze o salvataggi. */
#include "file.h"
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define TRATTO (64 << 10)
#define MAX_FOTO (24 << 20)
#define MAX_TROVATI 500
#define PAROLE 8
/* --- cercare: una ricerca alla volta, in un filo suo. Se nessuno chiede più come va, dopo dieci secondi smette --- */
enum { FERMA_, CERCO, FINITA, TROPPI, SMESSA };
typedef struct { char *via; int c; int64_t b, t; } Trovato;
static struct { char via[LUNGO], q[256]; const char *w[PAROLE]; int nw, numero, fase, n, viste, salti, vivo; time_t tocco; Trovato v[MAX_TROVATI]; } K;
static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER; static volatile int BASTA;
/* minuscole e senza accenti, così "citta" trova "Città". Vale per l'alfabeto latino; il resto si confronta com'è */
static void liscia(const char *s, char *o, size_t m) {
  static const char L[] = "aaaaaa\0ceeeeiiii\0nooooo\0ouuuuy\0\0"; size_t n = 0;
  for (const uint8_t *p = (const uint8_t *)s; *p && n + 3 < m; p++) {
    if (*p == 0xc3 && p[1] >= 0x80 && p[1] < 0xc0) { int k = (p[1] - 0x80) & 31; p++; if (L[k]) o[n++] = L[k]; else if (*p == 0xbf) o[n++] = 'y'; else { o[n++] = (char)0xc3; o[n++] = (char)(*p < 0xa0 && *p != 0x9f && *p != 0x97 ? *p + 32 : *p); } }
    else if ((*p == 0xcc && p[1] >= 0x80) || (*p == 0xcd && p[1] >= 0x80 && p[1] < 0xb0)) p++; /* accento scritto a parte, come fa il Mac */
    else o[n++] = *p >= 'A' && *p <= 'Z' ? (char)(*p + 32) : (char)*p;
  }
  o[n] = 0;
}
static size_t VERA; static char FINTA[LUNGO]; /* la radice della ricerca: quanto è lunga quella vera, e come la chiama la pagina */
static const char *prova(const char *p, const struct stat *s, int dove, void *x) {
  (void)x; if (dove == 2 || !p[VERA]) return NULL;
  char l[LUNGO], v[LUNGO]; const char *nome = strrchr(p, '/') + 1; int si = 1; liscia(nome, l, sizeof l); for (int i = 0; i < K.nw && si; i++) si = strstr(l, K.w[i]) != NULL;
  if (si && ((size_t)snprintf(v, sizeof v, "%s%s", FINTA, p + VERA) >= 900 || strstr(v, "/.plancia-") || !torna(v))) { si = 0; K.salti++; }
  pthread_mutex_lock(&M); K.viste++; if (time(NULL) - K.tocco > 10) BASTA = 1;
  if (si) { Trovato *t = K.v + K.n; if ((t->via = strdup(v))) { t->c = S_ISDIR(s->st_mode) ? 1 : S_ISREG(s->st_mode) ? 0 : 2; t->b = t->c == 1 ? -1 : s->st_size; t->t = s->st_mtime; if (++K.n >= MAX_TROVATI) K.fase = TROPPI, BASTA = 1; } }
  pthread_mutex_unlock(&M); return NULL;
}
static void in_uno(const char *via) {
  size_t l; char a[LUNGO], *r; int salti = 0; if (!zona(via, &l) || !montato(via, l) || !percorso(a, sizeof a, via)) return;
  if (!via[l]) { if (!(r = realpath(a, NULL))) return; snprintf(a, sizeof a, "%s", r); free(r); } /* la radice può essere un collegamento, fatto dalla PS5 */
  VERA = strlen(a); snprintf(FINTA, sizeof FINTA, "%s", via); percorri(a, prova, NULL, &BASTA, 1, &salti); K.salti += salti;
}
static void *cerca_filo(void *z) {
  (void)z; if (K.via[0]) in_uno(K.via);
  else for (int i = -1; i < 16 && !BASTA; i++) { char d[16]; if (i < 0) strcpy(d, "/data"); else snprintf(d, sizeof d, "/mnt/%s%d", i < 8 ? "usb" : "ext", i % 8); in_uno(d); }
  pthread_mutex_lock(&M); if (K.fase == CERCO) K.fase = BASTA ? SMESSA : FINITA; K.vivo = 0; pthread_mutex_unlock(&M); filo_fine(); return NULL;
}
static void smetti(void) { for (int i = 0; i < 100; i++) { pthread_mutex_lock(&M); int v = K.vivo; if (v) BASTA = 1; pthread_mutex_unlock(&M); if (!v) return; usleep(50000); } }
static int cerca(const char *corpo, const char *via, Testo *o) {
  static pthread_mutex_t UNA = PTHREAD_MUTEX_INITIALIZER; char q[256], l[256]; size_t r; if (campo(corpo, "q", q, sizeof q) != 1) return dice(o, 400, "vuota");
  for (char *c = q; *c; c++) if (*c == '*' || (unsigned char)*c < 32) *c = ' '; /* "*.png" cerca ".png" */
  liscia(q, l, sizeof l); if (!l[strspn(l, " ")]) return dice(o, 400, "vuota");
  if (via[0]) { char a[LUNGO]; struct stat s; if (!pulita(via) || !zona(via, &r)) return dice(o, 403, "percorso"); if (!montato(via, r) || !percorso(a, sizeof a, via) || (via[r] ? lstat(a, &s) : stat(a, &s)) || !S_ISDIR(s.st_mode)) return dice(o, 404, "sparito"); }
  pthread_mutex_lock(&UNA); smetti(); pthread_mutex_lock(&M); if (K.vivo || chiudo()) { pthread_mutex_unlock(&M); pthread_mutex_unlock(&UNA); return dice(o, 409, "occupato"); }
  for (int i = 0; i < K.n; i++) free(K.v[i].via);
  int k = K.numero + 1; memset(&K, 0, sizeof K); K.numero = k; K.fase = CERCO; K.vivo = 1; K.tocco = time(NULL); BASTA = 0; snprintf(K.via, sizeof K.via, "%s", via); memcpy(K.q, l, sizeof K.q);
  for (char *c = K.q; *c && K.nw < PAROLE;) { c += strspn(c, " "); if (!*c) break; K.w[K.nw++] = c; c += strcspn(c, " "); if (*c) *c++ = 0; }
  pthread_mutex_unlock(&M); if (filo(cerca_filo)) { pthread_mutex_lock(&M); K.vivo = 0; K.fase = SMESSA; pthread_mutex_unlock(&M); pthread_mutex_unlock(&UNA); return dice(o, 500, "memoria"); }
  pthread_mutex_unlock(&UNA); t_f(o, "{\"numero\":%d}", k); return 202;
}
static int cercando(const char *corpo, Testo *o) { /* da: quanti trovati ha già chi chiede */
  char n[12], d[12]; if (campo(corpo, "numero", n, sizeof n) != 1 || campo(corpo, "da", d, sizeof d) < 0) return dice(o, 400, "percorso");
  Origini *og = leggi_origini(); if (!og) return dice(o, 500, "memoria"); /* fuori dal blocco: legge il disco */
  int da = atoi(d), tot; Trovato *v = calloc(MAX_TROVATI, sizeof *v); if (!v) { free(og); return dice(o, 500, "memoria"); }
  pthread_mutex_lock(&M); if (!K.numero || atoi(n) != K.numero) { pthread_mutex_unlock(&M); free(v); free(og); return dice(o, 410, "scaduta"); }
  K.tocco = time(NULL); tot = K.n; if (da < 0 || da > tot) da = tot;
  for (int i = da; i < tot; i++) { v[i] = K.v[i]; v[i].via = strdup(K.v[i].via); }
  t_f(o, "{\"fase\":%d,\"viste\":%d,\"salti\":%d,\"voci\":[", K.fase, K.viste, K.salti); pthread_mutex_unlock(&M);
  for (int i = da, q = 0; i < tot; i++) { if (!v[i].via) continue; char su[LUNGO]; snprintf(su, sizeof su, "%s", v[i].via); *strrchr(su, '/') = 0; t_f(o, "%s{\"via\":", q++ ? "," : ""); t_js(o, v[i].via); t_f(o, ","); voce(o, v[i].via, v[i].c, v[i].b, 0, v[i].t, !cartella_ok(su), og); t_f(o, "}"); free(v[i].via); }
  t_f(o, "]}"); free(v); free(og); return 200;
}
/* --- guardare --- */
static int apri(const char *via, struct stat *s, const char **e) {
  char a[LUNGO]; if ((*e = prendi_ok(via))) return -1; if (!percorso(a, sizeof a, via)) { *e = "nome"; return -1; }
  int f = open(a, O_RDONLY | O_NOFOLLOW | O_NONBLOCK); if (f < 0) { *e = errno == ELOOP || errno == EMLINK ? "collegamento" : perche(errno); return -1; }
  if (fstat(f, s) || !S_ISREG(s->st_mode)) { close(f); *e = "non_file"; return -1; }
  return f;
}
static ssize_t prendi(int f, void *b, size_t n, int64_t da) { size_t k = 0; while (k < n) { ssize_t r = pread(f, (char *)b + k, n - k, da + (int64_t)k); if (r < 0 && errno == EINTR) continue; if (r < 0) return -1; if (!r) break; k += (size_t)r; } return (ssize_t)k; }
static void lettera(Testo *t, uint32_t c) { char b[4]; int n = 0; if (!c) c = ' '; if (c < 0x80) b[n++] = (char)c; else if (c < 0x800) b[n++] = (char)(0xc0 | c >> 6), b[n++] = (char)(0x80 | (c & 63)); else if (c < 0x10000) b[n++] = (char)(0xe0 | c >> 12), b[n++] = (char)(0x80 | (c >> 6 & 63)), b[n++] = (char)(0x80 | (c & 63)); else b[n++] = (char)(0xf0 | c >> 18), b[n++] = (char)(0x80 | (c >> 12 & 63)), b[n++] = (char)(0x80 | (c >> 6 & 63)), b[n++] = (char)(0x80 | (c & 63)); t_piu(t, b, (size_t)n); }
/* un tratto di testo per volta, tagliato a fine riga. coda=1: l'ultimo. Capisce UTF-8, UTF-16 col suo segno all'inizio e, se non è nessuno dei due, il vecchio alfabeto occidentale */
static int leggi(const char *corpo, const char *via, Testo *o) {
  char d[24], c[4]; const char *e; struct stat s; if (campo(corpo, "da", d, sizeof d) < 0 || campo(corpo, "coda", c, sizeof c) < 0 || strspn(d, "0123456789") != strlen(d) || strlen(d) > 15) return dice(o, 400, "percorso");
  int f = apri(via, &s, &e); if (f < 0) return dice(o, 409, e);
  int64_t tot = s.st_size, da = d[0] ? strtoll(d, NULL, 10) : 0; int coda = c[0] == '1'; if (coda) da = tot > TRATTO ? tot - TRATTO : 0; if (da > tot) da = tot;
  uint8_t *b = malloc(TRATTO + 1), t[4096]; ssize_t nt = b ? prendi(f, t, sizeof t, 0) : -1; if (nt < 0) { close(f); free(b); return dice(o, b ? 409 : 500, b ? "disco" : "memoria"); }
  int largo = nt > 1 && t[0] == 0xff && t[1] == 0xfe ? 1 : nt > 1 && t[0] == 0xfe && t[1] == 0xff ? 2 : 0; if (!largo && memchr(t, 0, (size_t)nt)) { close(f); free(b); return dice(o, 409, "non_testo"); }
  if (largo) da &= ~1LL;
  ssize_t n = prendi(f, b, TRATTO, da); close(f); if (n < 0) { free(b); return dice(o, 409, "disco"); }
  size_t i = 0, fine = (size_t)n; int ultimo = da + n >= tot, passo = largo ? 2 : 1, alto = largo == 2;
#define UNITA(k) (largo ? (uint32_t)(b[(k) + !alto] << 8 | b[(k) + alto]) : b[k])
  if (largo) fine &= ~(size_t)1;
  if (coda && da) { size_t k = 0; while (k < fine && UNITA(k) != '\n') k += (size_t)passo; if (k < fine) i = k + (size_t)passo; }
  if (!ultimo) { size_t k = fine; while (k > i && UNITA(k - (size_t)passo) != '\n') k -= (size_t)passo; if (k > i) fine = k; else if (!largo) { while (fine > i + TRATTO / 2 && (b[fine - 1] & 0xc0) == 0x80) fine--; if (fine > i && b[fine - 1] >= 0xc0) fine--; } else if (fine > i + 2 && (UNITA(fine - 2) & 0xfc00) == 0xd800) fine -= 2; }
  int64_t dove = da + (int64_t)i, resta = da + (int64_t)fine; Testo x = {0}; t_piu(&x, "", 0);
  if (largo) for (; i < fine; i += 2) { uint32_t u = UNITA(i); if (u == 0xfeff && !dove && !i) continue; if ((u & 0xfc00) == 0xd800 && i + 2 < fine && (UNITA(i + 2) & 0xfc00) == 0xdc00) { u = 0x10000 + ((u & 1023) << 10) + (UNITA(i + 2) & 1023); i += 2; } else if (u >= 0xd800 && u < 0xe000) u = 0xfffd; lettera(&x, u); }
  else { b[fine] = 0; for (size_t k = i; k < fine; k++) if (!b[k]) b[k] = ' '; if (!dove && fine > 2 && !memcmp(b, "\xef\xbb\xbf", 3)) i = 3; if (utf8_tutto((char *)b + i)) t_piu(&x, b + i, fine - i); else for (; i < fine; i++) lettera(&x, b[i]); }
  free(b); if (x.rotto) { free(x.s); return dice(o, 500, "memoria"); }
  t_f(o, "{\"b\":%lld,\"da\":%lld,\"fine\":%lld,\"testo\":", (long long)tot, (long long)dove, (long long)resta); t_js(o, x.s); t_f(o, "}"); free(x.s); return 200;
}
int guarda_immagine(const char *corpo, const char *chiave, int sulla_tv, Testo *o, const char **tipo) { /* i byte dell'immagine, se lo è davvero: lo dice l'inizio del file, non il nome */
  char via[LUNGO]; const char *e; struct stat s; *tipo = NULL; if (!sulla_tv && !file_chiave(chiave)) return dice(o, 401, "chiave"); if (campo(corpo, "via", via, LUNGO) != 1) return dice(o, 400, "percorso");
  int f = apri(via, &s, &e); if (f < 0) return dice(o, 409, e); if (s.st_size > MAX_FOTO) { close(f); return dice(o, 409, "foto_grande"); }
  size_t n = (size_t)s.st_size; uint8_t *b = calloc(1, n + 16); if (!b) { close(f); return dice(o, 500, "memoria"); }
  ssize_t k = prendi(f, b, n, 0); close(f); if (k < 0) { free(b); return dice(o, 409, "disco"); }
  *tipo = k < 12 ? NULL : !memcmp(b, "\x89PNG\r\n\x1a\n", 8) ? "image/png" : !memcmp(b, "\xff\xd8\xff", 3) ? "image/jpeg" : !memcmp(b, "GIF8", 4) ? "image/gif" : !memcmp(b, "RIFF", 4) && !memcmp(b + 8, "WEBP", 4) ? "image/webp" : !memcmp(b, "BM", 2) ? "image/bmp" : NULL;
  if (!*tipo) { free(b); return dice(o, 409, "non_foto"); }
  o->s = (char *)b; o->n = (size_t)k; o->c = n + 16; return 200;
}
int guarda_servi(const char *verbo, const char *corpo, const char *via, Testo *o) {
  if (!strcmp(verbo, "cerca")) return cerca(corpo, via, o);
  if (!strcmp(verbo, "cercando")) return cercando(corpo, o);
  if (!strcmp(verbo, "smetti")) { char n[12]; pthread_mutex_lock(&M); if (campo(corpo, "numero", n, sizeof n) == 1 && atoi(n) == K.numero) BASTA = 1; pthread_mutex_unlock(&M); t_f(o, "{}"); return 200; }
  if (!strcmp(verbo, "leggi")) return leggi(corpo, via, o);
  return 0;
}
void guarda_ferma(void) { BASTA = 1; }
void guarda_fine(void) { smetti(); pthread_mutex_lock(&M); for (int i = 0; i < K.n; i++) free(K.v[i].via); K.n = 0; pthread_mutex_unlock(&M); }
