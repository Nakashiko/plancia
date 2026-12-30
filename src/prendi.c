/* Gli scaricamenti da Internet: una coda, uno alla volta. I byte vanno in una cartella d'appoggio sul disco di arrivo; al loro posto ci arrivano solo interi e, se l'autore pubblica l'impronta, controllati.
   La coda sta in /data/plancia/scarichi: dopo uno spegnimento si riprende dal byte giusto, se il sito lo permette e il file è ancora lo stesso.
   I programmi del catalogo invece li installa Payload Manager: qui glielo si chiede soltanto. */
#include "file.h"
#include "rete.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#include <mbedtls/sha256.h>
#define MAX_CODA 40
#define MUCCHIO (1u << 20)
#define OGNI (32LL << 20) /* ogni quanti byte si mette al sicuro il punto di ripresa */
#define TENTATIVI 8
#define SERIE "/data/downloads" /* dove si scarica se non si sceglie altro: nasce da sola */
int PM_PORTA = 8084;
enum { ASPETTA, PRENDE, CONTROLLA, PAUSA, FATTO, ROTTO, MONTA }; static const char *const STATI[] = {"aspetta", "prende", "controlla", "pausa", "fatto", "rotto", "monta"}; /* i numeri stanno anche sul disco: i nuovi vanno in fondo */
typedef struct { char id[33], url[2048], via[LUNGO], nome[256], segno[160], sha[65], sito[256], errore[24], app[10]; int stato, prove, vuole; int64_t b, fatti; time_t quando; } Scarico; /* vuole: PAUSA o -1 (via), chiesto mentre scende; app: il codice, se è un'app del catalogo da installare */
static pthread_mutex_t Q = PTHREAD_MUTEX_INITIALIZER, G = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t SVEGLIA = PTHREAD_COND_INITIALIZER;
static Scarico *C[MAX_CODA], *CORRE; static int NC, VIVO; static pthread_t FACCHINO; static volatile int FERMO, SMETTO; static double VELOCE;
/* --- la coda sul disco. Con Q preso --- */
static int mia_cartella(void) { char a[LUNGO]; return percorso(a, sizeof a, "/data/plancia") && (!mkdir(a, 0777) || errno == EEXIST); }
static int PERSA; /* l'ultima volta la coda non è finita sul disco: la pagina lo dice, e si riprova a ogni sua domanda */
static int salva(void) { /* 1 = al sicuro sul disco. Se non ci riesce, sul disco resta quella di prima, intera */
  char a[LUNGO], b[LUNGO + 8]; PERSA = 1; if (!mia_cartella() || !percorso(a, sizeof a, "/data/plancia/scarichi.txt")) return 0;
  if (!NC) { PERSA = unlink(a) && errno != ENOENT; return !PERSA; }
  Testo t = {0}; for (int i = 0; i < NC; i++) { const Scarico *s = C[i]; t_f(&t, "%s\t%d\t%lld\t%lld\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", s->id, s->stato, (long long)s->b, (long long)s->fatti, s->sha, s->segno, s->sito, s->errore, s->via, s->nome, s->url, s->app); }
  snprintf(b, sizeof b, "%s.n", a); int f = t.rotto ? -1 : open(b, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0666), ok = f >= 0; for (size_t i = 0; ok && i < t.n;) { ssize_t k = write(f, t.s + i, t.n - i); if (k < 0 && errno == EINTR) continue; if (k <= 0) ok = 0; else i += (size_t)k; }
  if (ok && fsync(f)) ok = 0;
  if (f >= 0 && close(f)) ok = 0;
  if (ok && muovi(b, a)) ok = 0;
  if (!ok) unlink(b);
  free(t.s); PERSA = !ok; return ok;
}
static int copia_campo(char *o, size_t m, const char *p) { size_t l = strlen(p); if (l >= m) return 0; memcpy(o, p, l + 1); return 1; }
static int codice_app(const char *s) { return strlen(s) == 9 && strspn(s, "ABCDEFGHIJKLMNOPQRSTUVWXYZ") == 4 && strspn(s + 4, "0123456789") == 5; }
static void carica(void) {
  size_t n; char *b = (char *)leggi_file("/data/plancia/scarichi.txt", 1 << 20, &n), *t = b ? realloc(b, n + 1) : NULL; if (!t) { free(b); return; } b = t; b[n] = 0;
  for (char *r = b, *f; *r && NC < MAX_CODA; r = f) {
    f = r + strcspn(r, "\n"); if (*f) *f++ = 0; char *c[12]; int k = 0; for (char *p = r; k < 12; k++) { c[k] = p; char *z = strchr(p, '\t'); if (!z) { k++; break; } *z = 0; p = z + 1; } char niente[1] = ""; if (k == 11) c[k++] = niente; /* scritta da una Plancia fino alla 0.11 */ if (k != 12) continue;
    Scarico *s = calloc(1, sizeof *s); if (!s) break; s->stato = atoi(c[1]); s->b = strtoll(c[2], NULL, 10); s->fatti = strtoll(c[3], NULL, 10);
    int ok = strlen(c[0]) == 32 && strspn(c[0], "0123456789abcdef") == 32 && s->stato >= 0 && s->stato <= MONTA && s->b >= -1 && s->fatti >= 0 && copia_campo(s->id, 33, c[0]) && copia_campo(s->sha, 65, c[4]) && copia_campo(s->segno, 160, c[5]) && copia_campo(s->sito, 256, c[6]) && copia_campo(s->errore, 24, c[7]) && copia_campo(s->via, LUNGO, c[8]) && copia_campo(s->nome, 256, c[9]) && copia_campo(s->url, 2048, c[10]) && copia_campo(s->app, 10, c[11]) && (s->app[0] ? codice_app(s->app) : nome_ok(s->nome)) && pulita(s->via) && !rete_url(s->url);
    if (!ok) { free(s); continue; } if (s->stato < PAUSA || s->stato == MONTA) s->stato = ASPETTA, s->errore[0] = 0; C[NC++] = s;
  }
  free(b);
}
static int parte(const Scarico *s, char *o, size_t m) { char d[LUNGO]; return appoggio_via(s->via, d, sizeof d, "scarichi") && snprintf(o, m, "%s/%s", d, s->id) < (int)m; }
static void leva(int i) { char p[LUNGO + 40]; if (C[i]->app[0] && C[i]->stato != FATTO) monta_ripara(C[i]->app, C[i]->id); if (C[i]->stato != FATTO && parte(C[i], p, sizeof p)) unlink(p); free(C[i]); memmove(C + i, C + i + 1, (size_t)(--NC - i) * sizeof *C); }
/* --- uno scaricamento --- */
static int passeggero(const char *e) { static const char *const P[] = {"rete", "non_risponde", "sito_ignoto", "troppe_richieste", "sito", "cambiato"}; for (size_t i = 0; i < sizeof P / sizeof *P; i++) if (!strcmp(e, P[i])) return 1; return 0; }
static const char *scrivi(int f, const uint8_t *b, size_t n, int64_t da) { for (size_t i = 0; i < n;) { ssize_t k = pwrite(f, b + i, n - i, (off_t)(da + (int64_t)i)); if (k < 0 && errno == EINTR) continue; if (k <= 0) return perche(k ? errno : ENOSPC); i += (size_t)k; } return NULL; }
static const char *stretto(const char *via, int64_t servono) { char a[LUNGO]; int64_t l, t; return percorso(a, sizeof a, via) && spazio_disco(a, &l, &t) >= 0 && servono + MARGINE(via) > l ? "spazio" : NULL; }
static double adesso(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (double)t.tv_sec + (double)t.tv_nsec / 1e9; }
static const char *scende(Scarico *s, int f, uint8_t *b) {
  struct stat z; if (fstat(f, &z) || !S_ISREG(z.st_mode)) return "disco"; int64_t da = z.st_size < s->fatti ? z.st_size : s->fatti; if (!s->segno[0]) da = 0;
  if (s->b > 0 && da == s->b) return ftruncate(f, da) ? perche(errno) : NULL;
  Risposta r; const char *e; Rete *x = rete_apri(s->url, da, s->segno, &FERMO, &r, &e); if (!x) return e;
  if (r.pagina) { rete_chiudi(x); return "pagina"; }
  if (!e && ftruncate(f, r.da)) e = perche(errno);
  if (!e && r.tutto >= 0) e = stretto(s->via, r.tutto - r.da);
  pthread_mutex_lock(&Q); s->fatti = r.da; s->b = r.tutto; snprintf(s->segno, sizeof s->segno, "%s", strpbrk(r.segno, "\t\n") ? "" : r.segno); snprintf(s->sito, sizeof s->sito, "%s", r.sito); salva(); pthread_mutex_unlock(&Q);
  size_t k = 0; int64_t qui = r.da, sicuri = qui, conto = qui; double t0 = adesso(); long c = 1;
  while (!e && c > 0) {
    c = rete_leggi(x, b + k, MUCCHIO - k); if (c > 0) k += (size_t)c;
    if (k == MUCCHIO || (k && c <= 0)) {
      if ((e = scrivi(f, b, k, qui))) break;
      qui += (int64_t)k; k = 0; double t = adesso(); pthread_mutex_lock(&Q); s->fatti = qui; if (t - t0 >= 1) { double v = (double)(qui - conto) / (t - t0); VELOCE = VELOCE > 0 ? VELOCE * .6 + v * .4 : v; t0 = t; conto = qui; } pthread_mutex_unlock(&Q);
      if (qui - sicuri >= OGNI) { if (fsync(f)) e = perche(errno); else { sicuri = qui; pthread_mutex_lock(&Q); salva(); pthread_mutex_unlock(&Q); if (r.tutto < 0) e = stretto(s->via, OGNI); } }
    }
  }
  rete_chiudi(x); if (e) return e; if (fsync(f)) return perche(errno); if (c < 0) return FERMO ? "fermato" : "rete";
  if (r.tutto < 0) { pthread_mutex_lock(&Q); s->b = qui; pthread_mutex_unlock(&Q); }
  return s->b == qui ? NULL : "rete";
}
static const char *impronta(const Scarico *s, int f, uint8_t *b) {
  mbedtls_sha256_context h; uint8_t o[32]; char x[65]; mbedtls_sha256_init(&h); int e = mbedtls_sha256_starts(&h, 0); int64_t da = 0; ssize_t k = 0;
  while (!e && !FERMO && (k = pread(f, b, MUCCHIO, (off_t)da)) > 0) { e = mbedtls_sha256_update(&h, b, (size_t)k); da += k; }
  if (!e) e = mbedtls_sha256_finish(&h, o);
  mbedtls_sha256_free(&h); if (FERMO) return "fermato"; if (e || k < 0 || da != s->b) return "disco";
  for (int i = 0; i < 32; i++) snprintf(x + i * 2, 3, "%02x", o[i]);
  return strcasecmp(x, s->sha) ? "impronta" : NULL;
}
static const char *porta_giu(Scarico *s) {
  char d[LUNGO], p[LUNGO + 40], a[LUNGO], v[LUNGO]; struct stat z; const char *e = cartella_ok(s->via);
  if (e && !strcmp(e, "sparito") && (!strcmp(s->via, SERIE) || (s->app[0] && !strcmp(s->via, "/data/homebrew"))) && percorso(a, sizeof a, s->via)) { if (mkdir(a, 0777) && errno != EEXIST) return perche(errno); (void)!chmod(a, 0777); e = cartella_ok(s->via); }
  if (e) return e;
  if (!strncmp(s->via, "/data", 5) && !mia_cartella()) return "disco";
  if (!appoggio_via(s->via, d, sizeof d, "scarichi") || !parte(s, p, sizeof p)) return "nome";
  if (mkdir(d, 0777) && errno != EEXIST) return perche(errno);
  if (lstat(d, &z) || !S_ISDIR(z.st_mode)) return "collegamento";
  uint8_t *b = malloc(MUCCHIO); int f = b ? open(p, O_RDWR | O_CREAT | O_NOFOLLOW, 0666) : -1; if (f < 0) { e = b ? perche(errno) : "memoria"; free(b); return e; }
  e = scende(s, f, b); if (!e && s->sha[0]) { pthread_mutex_lock(&Q); s->stato = CONTROLLA; pthread_mutex_unlock(&Q); e = impronta(s, f, b); }
  if (!e && s->app[0]) { pthread_mutex_lock(&Q); s->stato = MONTA; pthread_mutex_unlock(&Q); e = monta(f, s->app, s->id, &FERMO); }
  free(b); if (!e) (void)!fchmod(f, 0777); if (close(f) && !e) e = perche(errno);
  if (e && (!strcmp(e, "impronta") || !strcmp(e, "cambiato") || !strcmp(e, "pagina"))) { unlink(p); pthread_mutex_lock(&Q); s->fatti = 0; s->segno[0] = 0; pthread_mutex_unlock(&Q); }
  if (!e && s->app[0]) { char *o; size_t n; unlink(p); rmdir(d); domanda(SM_PORTA, "POST", "/api/v1/scan", "Content-Type: application/json\r\n", "{}", &o, &n, 10); free(o); dimentica(); rileggi(); return NULL; } /* senza aspettare il suo prossimo giro */
  if (e || (e = cartella_ok(s->via))) return e;
  if (!unisci(v, s->via, s->nome)) return "nome";
  if (servizio(v)) return "protetto";
  if (c_e(v) && !doppione(v, s->via, s->nome, NULL, 0)) return "esiste"; /* mai sopra a un altro file */
  if (!percorso(a, sizeof a, v)) return "nome";
  if (muovi(p, a)) return perche(errno);
  rmdir(d); dimentica(); rileggi();
  pthread_mutex_lock(&Q); snprintf(s->nome, sizeof s->nome, "%s", strrchr(v, '/') + 1); pthread_mutex_unlock(&Q); return NULL;
}
static void *facchino(void *x) {
  (void)x; pthread_mutex_lock(&Q);
  while (!SMETTO) {
    Scarico *s = NULL; int attesa = 0; time_t ora = time(NULL); for (int i = 0; i < NC && !s; i++) if (C[i]->stato == ASPETTA) { if (C[i]->quando <= ora || C[i]->quando > ora + 120) s = C[i]; else attesa = 1; }
    if (!s) { if (attesa) { pthread_mutex_unlock(&Q); usleep(300000); pthread_mutex_lock(&Q); } else pthread_cond_wait(&SVEGLIA, &Q); continue; }
    CORRE = s; FERMO = 0; VELOCE = 0; s->stato = PRENDE; s->vuole = 0; int64_t prima = s->fatti; pthread_mutex_unlock(&Q);
    const char *e = porta_giu(s); char m[400] = "";
    pthread_mutex_lock(&Q); CORRE = NULL; VELOCE = 0;
    if (!e) { s->stato = FATTO; s->errore[0] = 0; snprintf(m, sizeof m, "Plancia: %.200s", s->nome); }
    else if (s->vuole < 0) { s->stato = ROTTO; for (int i = 0; i < NC; i++) if (C[i] == s) { leva(i); break; } }
    else if (SMETTO || (!s->vuole && !strcmp(e, "fermato"))) s->stato = ASPETTA, s->quando = 0; /* ripreso prima ancora di fermarsi */
    else if (s->vuole == PAUSA) s->stato = PAUSA, s->errore[0] = 0;
    else {
      static const int DOPO[] = {2, 4, 8, 15, 30, 60, 60, 60}; if (s->fatti > prima) s->prove = 0;
      snprintf(s->errore, sizeof s->errore, "%s", e); if (passeggero(e) && s->prove < TENTATIVI) { s->stato = ASPETTA; s->quando = time(NULL) + DOPO[s->prove++]; } else { s->stato = ROTTO; if (s->app[0]) monta_ripara(s->app, s->id); }
    }
    salva(); if (m[0]) { pthread_mutex_unlock(&Q); notifica(m); pthread_mutex_lock(&Q); }
  }
  pthread_mutex_unlock(&Q); return NULL;
}
static int al_lavoro(void) { if (!VIVO && !SMETTO) { pthread_attr_t t; pthread_attr_init(&t); pthread_attr_setstacksize(&t, 1 << 20); VIVO = !pthread_create(&FACCHINO, &t, facchino, NULL); pthread_attr_destroy(&t); } pthread_cond_signal(&SVEGLIA); return VIVO; } /* con Q preso */
void prendi_avvia(void) { pthread_mutex_lock(&Q); carica(); for (int i = 0; i < NC; i++) if (C[i]->stato == ASPETTA) { al_lavoro(); break; } pthread_mutex_unlock(&Q); }
static pthread_mutex_t NU = PTHREAD_MUTEX_INITIALIZER;
void prendi_chiudi(void) { pthread_mutex_lock(&Q); SMETTO = FERMO = 1; int v = VIVO; pthread_cond_signal(&SVEGLIA); pthread_mutex_unlock(&Q); if (v) pthread_join(FACCHINO, NULL); pthread_mutex_lock(&Q); while (NC) free(C[--NC]); VIVO = 0; pthread_mutex_unlock(&Q); pthread_mutex_lock(&G); pthread_mutex_unlock(&G); pthread_mutex_lock(&NU); pthread_mutex_unlock(&NU); negozio_fine(); rete_fine(); }
/* pezzi rimasti di uno scaricamento che non è più in coda; su un disco che gira tra più console si lasciano una settimana */
typedef struct { size_t l; } Pulizia;
static const char *orfano(const char *p, const struct stat *s, int dove, void *x) { (void)x; if (dove) return NULL; const char *n = strrchr(p, '/') + 1; for (int i = 0; i < NC; i++) if (!strcmp(C[i]->id, n)) return NULL; if (time(NULL) - s->st_mtime > 7 * 86400) unlink(p); return NULL; }
void prendi_pulisci(const char *disco) { char d[LUNGO]; struct stat s; volatile int mai = 0; if (!appoggio_via(disco, d, sizeof d, "scarichi") || lstat(d, &s) || !S_ISDIR(s.st_mode) || pthread_mutex_trylock(&Q)) return; percorri(d, orfano, NULL, &mai, 1, NULL); pthread_mutex_unlock(&Q); }
/* --- cosa c'è dietro un indirizzo --- */
const char *j_salta(const char *p) { /* dopo un valore JSON; NULL = rotto */
  if (*p == '"') { for (p++; *p && *p != '"'; p++) if (*p == '\\' && p[1]) p++; return *p ? p + 1 : NULL; }
  if (*p == '{' || *p == '[') { int n = 0; for (; *p; p++) { if (*p == '"') { if (!(p = j_salta(p))) return NULL; p--; } else if (*p == '{' || *p == '[') n++; else if ((*p == '}' || *p == ']') && !--n) return p + 1; } return NULL; }
  return p + strcspn(p, ",]} \t\r\n");
}
const char *j_vuoti(const char *p) { return p + strspn(p, " \t\r\n"); }
const char *j_chiave(const char *o, const char *k) { /* il valore di k in questo oggetto, senza entrare negli altri */
  size_t l = strlen(k); if (*(o = j_vuoti(o)) != '{') return NULL; o = j_vuoti(o + 1);
  while (*o == '"') { const char *f = j_salta(o); if (!f) return NULL; int si = (size_t)(f - o) == l + 2 && !memcmp(o + 1, k, l); o = j_vuoti(f); if (*o != ':') return NULL; o = j_vuoti(o + 1); if (si) return o; if (!(o = j_salta(o))) return NULL; o = j_vuoti(o); if (*o != ',') return NULL; o = j_vuoti(o + 1); }
  return NULL;
}
int j_testo(const char *o, const char *k, char *b, size_t m) { b[0] = 0; const char *v = j_chiave(o, k), *f = v ? j_salta(v) : NULL; return f && json_prendi(v, (size_t)(f - v), (const char *const[]){NULL}, b, m); }
char *scarica_testo(const char *u, size_t max, const char **e, int *stato, size_t *n) {
  Risposta r; Rete *x = rete_apri(u, 0, NULL, &SMETTO, &r, e); *stato = r.stato; if (!x) return NULL; Testo t = {0}; char b[8192]; long k; while ((k = rete_leggi(x, b, sizeof b)) > 0 && t.n < max) t_piu(&t, b, (size_t)k);
  rete_chiudi(x); if (k || t.rotto) { *e = k < 0 ? "rete" : k ? "sito" : "memoria"; free(t.s); return NULL; } t_piu(&t, "", 1); if (t.rotto) { *e = "memoria"; free(t.s); return NULL; } if (n) *n = t.n - 1; return t.s;
}
static void nome_pulito(char *o, size_t m, const char *p) { size_t n = 0; while (*p == ' ') p++; for (; *p && n + 1 < m && n < 180; p++) { unsigned char c = (unsigned char)*p; o[n++] = c < 32 || c == 127 || strchr("/\\:*?\"<>|", c) ? '_' : (char)c; } while (n && ((unsigned char)o[n - 1] & 0xc0) == 0x80 && *p) n--; while (n && (o[n - 1] == ' ' || o[n - 1] == '.')) n--; o[n] = 0; if (!nome_ok(o)) snprintf(o, m, "download"); }
/* github.com/autore/progetto, anche con /releases, /releases/latest o /releases/tag/x: 1 = è una pagina di progetto */
static int progetto(const char *u, char *repo, size_t m, char *tag, size_t k) {
  if (strncasecmp(u, "https://github.com/", 19) && strncasecmp(u, "https://www.github.com/", 23)) return 0;
  const char *p = strchr(u + 8, '/') + 1; size_t a = strcspn(p, "/?#"), b; if (!a || p[a] != '/') return 0; b = strcspn(p + a + 1, "/?#"); size_t l = a + 1 + b; if (!b || l >= m) return 0;
  for (size_t i = 0; i < l; i++) if (!strchr("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_./", p[i])) return 0;
  memcpy(repo, p, l); repo[l] = 0; if (b > 4 && !strcmp(repo + l - 4, ".git")) repo[l - 4] = 0; if (strstr(repo, "..")) return 0; p += l; tag[0] = 0; size_t f = strcspn(p, "?#");
  if (!f || (f == 1 && *p == '/')) return 1;
  if (strncmp(p, "/releases", 9)) return 0;
  p += 9; f -= 9; if (!f || (f == 1 && *p == '/') || (f >= 7 && !strncmp(p, "/latest", 7))) return 1;
  if (f > 5 && f - 5 < k && !strncmp(p, "/tag/", 5)) { memcpy(tag, p + 5, f - 5); tag[f - 5] = 0; if (strpbrk(tag, "/\"' <>")) return 0; return 1; }
  return 0;
}
static int guarda(const char *u, Testo *o) {
  char repo[200], tag[200], q[600]; const char *e = NULL; int st = 0; while (*u == ' ') u++;
  if (progetto(u, repo, sizeof repo, tag, sizeof tag)) {
    snprintf(q, sizeof q, tag[0] ? "https://api.github.com/repos/%s/releases/tags/%s" : "https://api.github.com/repos/%s/releases/latest", repo, tag); char *b = scarica_testo(q, 4 << 20, &e, &st, NULL); const char *v = b; int prova = 0;
    if (!b && st == 404 && !tag[0]) { snprintf(q, sizeof q, "https://api.github.com/repos/%s/releases?per_page=1", repo); if ((b = scarica_testo(q, 4 << 20, &e, &st, NULL))) { v = j_vuoti(b); if (*v == '[') v = j_vuoti(v + 1); prova = 1; if (*v != '{') { free(b); return dice(o, 409, "nessuna_versione"); } } }
    if (!b) return dice(o, 409, st == 403 || st == 429 ? "troppe_richieste" : e);
    char n[300], d[40], x[2048], y[100], z[40]; int k = 0; if (!j_testo(v, "tag_name", n, sizeof n)) { free(b); return dice(o, 409, "sito"); } j_testo(v, "published_at", d, sizeof d); d[10] = 0;
    t_f(o, "{\"tipo\":\"progetto\",\"repo\":"); t_js(o, repo); t_f(o, ",\"ver\":"); t_js(o, n); t_f(o, ",\"data\":"); t_js(o, d); t_f(o, ",\"prova\":%s,\"file\":[", prova ? "true" : "false");
    const char *a = j_chiave(v, "assets"); if (a && *a == '[') for (a = j_vuoti(a + 1); *a == '{' && k < 100;) {
      const char *f = j_salta(a); if (!f) break;
      if (j_testo(a, "name", n, sizeof n) && j_testo(a, "browser_download_url", x, sizeof x) && !rete_url(x)) { char p[256]; nome_pulito(p, sizeof p, n); j_testo(a, "size", z, sizeof z); if (!j_testo(a, "digest", y, sizeof y) || strncmp(y, "sha256:", 7) || strlen(y) != 71) y[0] = 0; t_f(o, k++ ? ",{\"n\":" : "{\"n\":"); t_js(o, p); t_f(o, ",\"b\":%lld,\"url\":", strtoll(z, NULL, 10)); t_js(o, x); t_f(o, ",\"sha\":\"%s\"}", y[0] && strspn(y + 7, "0123456789abcdef") == 64 ? y + 7 : ""); }
      a = j_vuoti(f); if (*a == ',') a = j_vuoti(a + 1);
    }
    t_f(o, "]}"); free(b); return 200;
  }
  Risposta r; Rete *x = rete_apri(u, 0, NULL, &SMETTO, &r, &e); if (!x) return dice(o, 409, e); rete_chiudi(x); if (r.pagina) return dice(o, 409, "pagina");
  char p[256]; nome_pulito(p, sizeof p, r.nome); t_f(o, "{\"tipo\":\"file\",\"n\":"); t_js(o, p); t_f(o, ",\"b\":%lld,\"sito\":", (long long)r.tutto); t_js(o, r.sito); t_f(o, ",\"riprende\":%s}", r.segno[0] ? "true" : "false"); return 200;
}
/* --- è uscita una Plancia nuova? Lo si chiede a GitHub quando si apre la pagina, al massimo una volta al giorno. Si può spegnere.
   In /data/plancia/nuova: spento o no, l'ultima domanda, versione e giorno; poi le novità scritte da chi pubblica --- */
#define MIA "https://api.github.com/repos/Nakashiko/plancia/releases/latest"
#define NUOVA "/data/plancia/nuova"
#define GIORNO 86400
static struct { int letta, spenta; int64_t quando, riprova; char ver[40], data[12], note[8000]; } U;
static int ver_ok(const char *v) { return *v && strspn(v, "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-_") == strlen(v); }
static int salva_nuova(void) { /* intera o niente. 1 = fatto */
  char a[LUNGO], b[LUNGO + 8], t[8200]; if (!mia_cartella() || !percorso(a, sizeof a, NUOVA)) return 0;
  int n = snprintf(t, sizeof t, "%d\t%lld\t%s\t%s\n%s", U.spenta, (long long)U.quando, U.ver, U.data, U.note); snprintf(b, sizeof b, "%s.n", a); if (n <= 0 || n >= (int)sizeof t) return 0;
  int f = open(b, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0666), ok = f >= 0 && write(f, t, (size_t)n) == n; if (ok && fsync(f)) ok = 0;
  if (f >= 0 && close(f)) ok = 0;
  if (ok && muovi(b, a)) ok = 0;
  if (!ok) unlink(b);
  return ok;
}
static void leggi_nuova(void) {
  size_t n; char *b = (char *)leggi_file(NUOVA, 16 << 10, &n), x[8200], *r[4], *p = x; U.letta = 1; if (!b) return;
  snprintf(x, sizeof x, "%.*s", (int)(n < sizeof x ? n : sizeof x - 1), b); free(b); char *note = strchr(x, '\n'); if (!note) return; *note++ = 0;
  for (int i = 0; i < 4; i++) { r[i] = p; if (i < 3) { if (!(p = strchr(p, '\t'))) return; *p++ = 0; } }
  U.spenta = r[0][0] == '1'; U.quando = strtoll(r[1], NULL, 10); if (!ver_ok(r[2]) || strlen(r[2]) >= sizeof U.ver) return;
  snprintf(U.ver, sizeof U.ver, "%s", r[2]); snprintf(U.data, sizeof U.data, "%.10s", r[3]); snprintf(U.note, sizeof U.note, "%s", note);
}
static void chiedi_nuova(int64_t ora) {
  int64_t era = U.quando; U.quando = ora; U.riprova = ora + 3600; if (!salva_nuova()) { U.quando = era; return; } /* se non lo può ricordare non chiede: lo rifarebbe a ogni avvio */
  const char *e; int st = 0; char v[40], *b = scarica_testo(MIA, 1 << 20, &e, &st, NULL); const char *j = b ? j_vuoti(b) : "";
  if (*j == '{' && j_testo(j, "tag_name", v, sizeof v) && ver_ok(v)) { memcpy(U.ver, v, sizeof v); j_testo(j, "published_at", U.data, sizeof U.data); U.data[10] = 0; if (strspn(U.data, "0123456789-") != 10) U.data[0] = 0; j_testo(j, "body", U.note, sizeof U.note); }
  else if (!b && !st) U.quando = era; /* non ha risposto nessuno: si riprova tra un'ora */
  free(b); salva_nuova();
}
int nuova_servi(const char *corpo, int padrone, Testo *o) {
  char x[4]; int c = campo(corpo, "controlla", x, sizeof x), si = !strcmp(x, "si"), h = 200; if (c && (c < 0 || (!si && strcmp(x, "no")))) return dice(o, 400, "percorso"); if (c && !padrone) return dice(o, 401, "chiave");
  pthread_mutex_lock(&NU); if (!U.letta) leggi_nuova(); int64_t ora = (int64_t)time(NULL), fa = ora - U.quando, tra = U.riprova - ora;
  if (c && U.spenta == si) { U.spenta = !si; if (!salva_nuova()) { U.spenta = si; h = dice(o, 409, "non_salvata"); } }
  if (h == 200) { /* l'orologio può tornare indietro: un'ora futura non conta */
    if (!U.spenta && !SMETTO && (fa >= GIORNO || fa < 0) && (tra <= 0 || tra > 3600)) chiedi_nuova(ora);
    t_f(o, "{\"controlla\":%s,\"ver\":", U.spenta ? "false" : "true"); t_js(o, U.ver); t_f(o, ",\"data\":"); t_js(o, U.data); t_f(o, ",\"note\":"); t_js(o, U.note); t_f(o, "}");
  }
  pthread_mutex_unlock(&NU); return h;
}
/* --- Payload Manager --- */
static int pm(const char *verbo, const char *via, Testo *o, int secondi) { /* la sua risposta così com'è, se è JSON */
  char *b; size_t n; int h = domanda(PM_PORTA, verbo, via, "X-PLDMGR-Request: 1\r\n", "", &b, &n, secondi); if (h < 0) return dice(o, 409, "pm_spento");
  const char *p = b ? j_vuoti(b) : ""; if ((h != 200 && h != 400) || (*p != '{' && *p != '[') || strlen(b) != n) { free(b); return dice(o, 409, "pm_rifiuta"); } t_piu(o, b, n); free(b); return 200;
}
static int sicuro(const char *s, const char *in_piu) { if (!*s) return 0; for (; *s; s++) if (!((*s >= '0' && *s <= '9') || ((*s | 32) >= 'a' && (*s | 32) <= 'z') || strchr(in_piu, *s))) return 0; return 1; }
static int installa(const char *corpo, Testo *o) {
  char id[128], da[1024], u[3300]; if (campo(corpo, "prog", id, sizeof id) != 1 || campo(corpo, "da", da, sizeof da) != 1 || !sicuro(id, "-_.") || rete_url(da)) return dice(o, 400, "percorso");
  if (!strcmp(id, "pldmgr")) return dice(o, 409, "pm_da_solo"); /* si aggiorna dalla sua pagina: poi va riavviato */
  int k = snprintf(u, sizeof u, "/repository_install?mode=replace&id=%s&source_url=", id); for (const char *c = da; *c; c++) k += sicuro((char[]){*c, 0}, "-_.~") ? snprintf(u + k, sizeof u - (size_t)k, "%c", *c) : snprintf(u + k, sizeof u - (size_t)k, "%%%02X", (unsigned char)*c);
  int h = pm("POST", u, o, 180); if (h == 200) rileggi(); return h;
}
static int in_pm(const char *via, Testo *o) { /* un programma già sul disco: lo si consegna a Payload Manager */
  const char *e = prendi_ok(via), *n = strrchr(via, '/'), *p = n ? strrchr(n, '.') : NULL; char a[LUNGO], u[800], m[4]; struct stat s; if (e) return dice(o, 409, e); if (!p || strcasecmp(p, ".elf") || !percorso(a, sizeof a, via) || lstat(a, &s) || !S_ISREG(s.st_mode) || s.st_size > 128 << 20) return dice(o, 409, "non_programma");
  int f = open(a, O_RDONLY | O_NOFOLLOW); if (f < 0) return dice(o, 409, perche(errno)); if (pread(f, m, 4, 0) != 4 || memcmp(m, "\x7f" "ELF", 4)) { close(f); return dice(o, 409, "non_programma"); }
  int k = snprintf(u, sizeof u, "/manage:upload?mode=replace&filename="); for (const char *c = n + 1; *c && k < 780; c++) k += sicuro((char[]){*c, 0}, "-_.") ? snprintf(u + k, sizeof u - (size_t)k, "%c", *c) : snprintf(u + k, sizeof u - (size_t)k, "%%%02X", (unsigned char)*c);
  int h = consegna_file(PM_PORTA, u, "X-PLDMGR-Request: 1\r\nContent-Type: application/octet-stream\r\n", f, s.st_size, 60); close(f); if (h != 200) return dice(o, 409, h < 0 ? "pm_spento" : "pm_rifiuta"); rileggi(); t_f(o, "{\"fatto\":true}"); return 200;
}
/* Un gioco o un'app aperta ha la sua cartella in /mnt/sandbox; quelle NPXS sono pezzi del sistema, sempre lì. 1 sì, 0 no, -1 non si sa */
static int qualcosa_aperto(void) {
  char a[LUNGO]; DIR *d = percorso(a, sizeof a, "/mnt/sandbox") ? opendir(a) : NULL; if (!d) return -1; int r = 0;
  for (struct dirent *e; (e = readdir(d));) { const char *n = e->d_name; r |= strlen(n) > 9 && n[9] == '_' && strspn(n, "ABCDEFGHIJKLMNOPQRSTUVWXYZ") == 4 && strspn(n + 4, "0123456789") == 5 && strncmp(n, "NPXS", 4); }
  closedir(d); return r;
}
/* un errore dell'interfaccia di Payload Manager, detto con le nostre parole */
static const char *pm_api(const char *verbo, const char *via, char **b, int secondi) {
  size_t n; char x[40] = ""; *b = NULL; int h = domanda(PM_PORTA, verbo, via, "X-PLDMGR-Request: 1\r\n", "", b, &n, secondi); if (h < 0) return "pm_spento";
  if (h == 200 && *b && *j_vuoti(*b) == '{') return NULL;
  if (*b && *j_vuoti(*b) == '{') j_testo(j_vuoti(*b), "error", x, sizeof x);
  free(*b); *b = NULL; return !strcmp(x, "api_disabled") ? "pm_api_spenta" : !strcmp(x, "not_installed") ? "pm_senza" : !strcmp(x, "launch_failed") ? "pm_non_parte" : h == 404 ? "pm_vecchio" : "pm_rifiuta";
}
#ifdef PC
#define ASPETTO 8  /* secondi prima di arrendersi */
#define REGGE 2    /* secondi in cui la copia nuova deve restare da sola in funzione */
#else
#define ASPETTO 75 /* ShadowMountPlus aspetta fino a un minuto che la copia di prima finisca */
#define REGGE 4
#endif
/* Riavvia un programma: lo avvia Payload Manager, la copia nuova chiude quella di prima, e qui si guarda se è successo davvero.
   Nessuna copia viene chiusa a forza. "fatto" vuol dire: ce n'è una, è partita adesso, e quella di prima non c'è più. */
static int riavvia(const char *corpo, Testo *o) {
  static pthread_mutex_t R = PTHREAD_MUTEX_INITIALIZER; char da[4], posto[100], cerco[120], x[160], u[600], *b; int64_t t[16], ultimo = 0; const char *e = NULL;
  if (campo(corpo, "da", da, sizeof da) != 1 || (strcmp(da, "r") && strcmp(da, "l")) || campo(corpo, "posto", posto, sizeof posto) != 1 || !sicuro(posto, "-_.@+ ") || posto[0] == '.') return dice(o, 400, "percorso");
  if (!si_riavvia(posto)) return dice(o, 409, "non_si_riavvia");
  if (pthread_mutex_trylock(&R)) return dice(o, 409, "gia_riavvio");
  int io = !strncasecmp(posto, "plancia", 7), n = nati(posto, t, 16); if (n < 0) e = "non_so"; else if (!n) e = "non_corre"; for (int i = 0; i < n; i++) if (t[i] > ultimo) ultimo = t[i];
  pthread_mutex_lock(&Q); if (!e && (CORRE || SMETTO)) e = "lavoro_in_corso"; pthread_mutex_unlock(&Q); if (!e && (file_attivo() || rimuovi_attiva())) e = "lavoro_in_corso";
  if (!e && !io) { int g = qualcosa_aperto(); if (g) e = g > 0 ? "gioco_aperto" : "non_so"; }
  /* il nome della copia installata lo dice lui: non si conserva e non si inventa */
  snprintf(cerco, sizeof cerco, "%s/%s", *da == 'r' ? "repo" : "local", posto); x[0] = 0;
  if (!e) {
    int k = snprintf(u, sizeof u, "/api/v1/status?id="); for (const char *c = posto; *c && *c != '@'; c++) k += sicuro((char[]){*c, 0}, "-_.") ? snprintf(u + k, sizeof u - (size_t)k, "%c", *c) : snprintf(u + k, sizeof u - (size_t)k, "%%%02X", (unsigned char)*c);
    if (!(e = pm_api("GET", u, &b, 40))) {
      const char *s = j_chiave(j_vuoti(b), "slots"); int trovato = 0;
      if (s && *s == '[') for (s = j_vuoti(s + 1); *s == '{' && !trovato;) { const char *f = j_salta(s); if (!f) break; trovato = j_testo(s, "slot", x, sizeof x) && !strcmp(x, cerco); s = j_vuoti(f); if (*s == ',') s = j_vuoti(s + 1); }
      free(b); if (!trovato) e = "pm_senza";
    }
  }
  if (!e) {
    int k = snprintf(u, sizeof u, "/api/v1/launch?slot="); for (const char *c = x; *c; c++) k += sicuro((char[]){*c, 0}, "-_.") ? snprintf(u + k, sizeof u - (size_t)k, "%c", *c) : snprintf(u + k, sizeof u - (size_t)k, "%%%02X", (unsigned char)*c);
    if (!(e = pm_api("POST", u, &b, 40))) free(b);
  }
  const char *esito = "io"; /* Plancia non può guardare la propria sostituzione: lo fa la pagina, quando risponde quella nuova */
  if (!e && !io) {
    int regge = 0, nuove = 0, vecchie = n, vuoto = 0; esito = NULL;
    for (int i = 0; i < ASPETTO * 2 && !esito && !SMETTO; i++) {
      usleep(500000); if ((n = nati(posto, t, 16)) < 0) continue;
      nuove = vecchie = 0; for (int k = 0; k < n; k++) *(t[k] > ultimo ? &nuove : &vecchie) += 1;
      regge = nuove == 1 && !vecchie ? regge + 1 : 0; vuoto = n ? 0 : vuoto + 1;
      if (regge >= REGGE * 2) esito = "fatto"; else if (vuoto >= 20) esito = "spento";
    }
    if (!esito) esito = nuove && vecchie ? "due" : nuove > 1 ? "due" : vecchie ? "resta" : nuove ? "fatto" : "spento";
    riguarda();
  }
  pthread_mutex_unlock(&R); if (e) return dice(o, 409, e);
  t_f(o, "{\"esito\":\"%s\"}", esito); return 200;
}
/* --- le richieste della pagina --- */
static int coda(Testo *o) {
  pthread_mutex_lock(&Q); if (PERSA) salva(); t_f(o, "{\"v\":%.0f,\"serie\":\"" SERIE "\",\"salvata\":%s,\"coda\":[", VELOCE, PERSA ? "false" : "true");
  for (int i = 0; i < NC; i++) { const Scarico *s = C[i]; int m = s->stato == MONTA; t_f(o, "%s{\"id\":\"%s\",\"app\":\"%s\",\"stato\":\"%s\",\"b\":%lld,\"fatti\":%lld,\"firma\":%s,\"errore\":\"%s\",\"n\":", i ? "," : "", s->id, s->app, STATI[s->stato], (long long)(m ? MONTA_TUTTI : s->b), (long long)(m ? MONTA_FATTI : s->stato == FATTO ? s->b : s->fatti), s->sha[0] ? "true" : "false", s->errore); t_js(o, s->nome); t_f(o, ",\"via\":"); t_js(o, s->via); t_f(o, ",\"sito\":"); t_js(o, s->sito); t_f(o, "}"); }
  t_f(o, "]}"); pthread_mutex_unlock(&Q); return 200;
}
static int in_coda(Scarico *s, const char *e, Testo *o);
static int accoda(const char *corpo, const char *via, Testo *o) {
  Scarico *s = calloc(1, sizeof *s); if (!s) return dice(o, 500, "memoria"); char b[24], u[2048]; const char *e = NULL; s->b = -1;
  if (campo(corpo, "url", u, sizeof u) != 1 || campo(corpo, "nome", s->nome, sizeof s->nome) != 1 || campo(corpo, "sha", s->sha, sizeof s->sha) < 0 || !copia_campo(s->via, LUNGO, via[0] ? via : SERIE)) e = "percorso";
  if (!e) { const char *p = u + strspn(u, " "); snprintf(s->url, sizeof s->url, "%s", p); s->url[strcspn(s->url, " ")] = 0; e = rete_url(s->url); }
  if (!e && s->sha[0] && (strlen(s->sha) != 64 || strspn(s->sha, "0123456789abcdefABCDEF") != 64)) e = "impronta";
  if (!e && !nome_ok(s->nome)) e = "nome";
  if (!e && (e = cartella_ok(s->via)) && !strcmp(e, "sparito") && !strcmp(s->via, SERIE)) e = NULL;
  if (!e && campo(corpo, "b", b, sizeof b) == 1 && b[0] != '-') { s->b = strtoll(b, NULL, 10); e = stretto(strcmp(s->via, SERIE) ? s->via : "/data", s->b); } if (!e && a_caso(s->id)) e = "codice";
  if (!e) { size_t l = strcspn(s->url + 8, "/:?#"); snprintf(s->sito, sizeof s->sito, "%.*s", (int)l, s->url + 8); }
  return in_coda(s, e, o);
}
static int in_coda(Scarico *s, const char *e, Testo *o) { /* da qui s è suo */
  pthread_mutex_lock(&Q);
  for (int i = 0; i < NC && !e; i++) if (C[i]->stato != FATTO && (s->app[0] ? !strcmp(C[i]->app, s->app) : !strcmp(C[i]->url, s->url) && uguale(C[i]->via, s->via))) e = "gia_in_coda";
  for (int i = 0; i < NC && !e && NC >= MAX_CODA; i++) if (C[i]->stato == FATTO) leva(i--);
  if (!e && NC >= MAX_CODA) e = "troppe";
  if (!e) { C[NC++] = s; int prima = PERSA; if (!al_lavoro()) { NC--; e = "memoria"; } else if (!salva()) { NC--; PERSA = prima; e = "non_salvata"; } /* Q è ancora preso: nessuno ha cominciato a scaricarlo */ else { t_f(o, "{\"id\":\"%s\"}", s->id); s = NULL; } }
  pthread_mutex_unlock(&Q); free(s); return e ? dice(o, 409, e) : 200;
}
static int app(const char *corpo, Testo *o) { /* un'app del catalogo: indirizzo e impronta li dice il catalogo firmato, non chi la chiede */
  char id[64], x[80], dove[LUNGO], *j, *q; size_t n; int agg, a; const char *e = NULL; if (campo(corpo, "app", id, sizeof id) != 1) return dice(o, 400, "percorso");
  int h = domanda(SM_PORTA, "POST", "/api/v1/version", "Content-Type: application/json\r\n", "{}", &q, &n, 8); free(q); if (h != 200) return dice(o, 409, "sm_spento"); /* è lui che la fa comparire tra i giochi */
  if (!(j = negozio_scheda(id, &e))) return dice(o, 409, e);
  Scarico *s = calloc(1, sizeof *s); if (!s) { free(j); return dice(o, 500, "memoria"); }
  if (!j_testo(j, "format", x, sizeof x) || strcmp(x, "zip")) e = "zip_tipo";
  if (!e && (!j_testo(j, "titleid", s->app, sizeof s->app) || !codice_app(s->app) || !j_testo(j, "artifact_url", s->url, sizeof s->url) || rete_url(s->url) || !j_testo(j, "sha256", s->sha, sizeof s->sha) || strlen(s->sha) != 64 || strspn(s->sha, "0123456789abcdef") != 64 || !j_testo(j, "name", s->nome, sizeof s->nome) || !s->nome[0])) e = "sito";
  for (char *p = s->nome; *p; p++) if ((unsigned char)*p < 32) *p = ' ';
  s->b = j_testo(j, "size", x, sizeof x) && x[0] >= '1' && x[0] <= '9' ? strtoll(x, NULL, 10) : -1; free(j);
  if (!e && !(e = monta_dove(s->app, dove, &agg))) { if (agg && (a = monta_aperta(s->app))) e = a > 0 ? "app_aperta" : "incerto"; *strrchr(dove, '/') = 0; snprintf(s->via, sizeof s->via, "%s", dove); if (!e && s->b > 0) e = stretto(!strcmp(dove, "/data/homebrew") ? "/data" : dove, s->b * 2); } /* lo zip e quello che contiene */
  if (!e && a_caso(s->id)) e = "codice";
  if (!e) { size_t l = strcspn(s->url + 8, "/:?#"); snprintf(s->sito, sizeof s->sito, "%.*s", (int)l, s->url + 8); }
  return in_coda(s, e, o);
}
static int tocca(const char *verbo, const char *corpo, Testo *o) {
  char id[40]; if (campo(corpo, "id", id, sizeof id) != 1) return dice(o, 400, "percorso"); int pausa = !strcmp(verbo, "pausa"), via = !strcmp(verbo, "togli"), tutti = !strcmp(id, "finiti"), ce = tutti; pthread_mutex_lock(&Q);
  for (int i = 0; i < NC; i++) {
    Scarico *s = C[i]; if (tutti ? !via || s->stato != FATTO : strcmp(s->id, id)) continue;
    ce = 1; if (s == CORRE) { if (pausa || via) { s->vuole = via ? -1 : PAUSA; FERMO = 1; } else s->vuole = 0; }
    else if (via) leva(i--); else if (pausa) { if (s->stato == ASPETTA) s->stato = PAUSA; } else if (s->stato == PAUSA || s->stato == ROTTO || s->stato == ASPETTA) { s->stato = ASPETTA; s->prove = 0; s->quando = 0; s->errore[0] = 0; al_lavoro(); }
    if (!tutti) break;
  }
  if (ce) salva();
  pthread_mutex_unlock(&Q); return ce ? coda(o) : dice(o, 410, "sparito");
}
int prendi_servi(const char *verbo, const char *corpo, const char *via, Testo *o) {
  if (!strcmp(verbo, "coda")) return coda(o);
  if (!strcmp(verbo, "accoda")) return accoda(corpo, via, o);
  if (!strcmp(verbo, "pausa") || !strcmp(verbo, "riprendi") || !strcmp(verbo, "togli")) return tocca(verbo, corpo, o);
  if (!strcmp(verbo, "guarda")) { char u[2048]; if (campo(corpo, "url", u, sizeof u) != 1) return dice(o, 400, "indirizzo"); if (pthread_mutex_trylock(&G)) return dice(o, 409, "occupato"); int r = SMETTO ? dice(o, 409, "occupato") : guarda(u, o); pthread_mutex_unlock(&G); return r; }
  if (!strcmp(verbo, "negozio") || !strcmp(verbo, "scheda") || !strcmp(verbo, "app")) {
    pthread_mutex_lock(&G); int r; char id[64], *j; const char *e = NULL; if (SMETTO) r = dice(o, 409, "occupato"); else if (!strcmp(verbo, "negozio")) r = negozio_elenco(o); else if (!strcmp(verbo, "app")) r = app(corpo, o);
    else if (campo(corpo, "app", id, sizeof id) != 1) r = dice(o, 400, "percorso"); else if ((j = negozio_scheda(id, &e))) { t_piu(o, j, strlen(j)); free(j); r = 200; } else r = dice(o, 409, e);
    pthread_mutex_unlock(&G); return r;
  }
  if (!strcmp(verbo, "catalogo")) return pm("GET", "/repository_payloads", o, 30);
  if (!strcmp(verbo, "installa")) return installa(corpo, o);
  if (!strcmp(verbo, "in_pm")) return in_pm(via, o);
  if (!strcmp(verbo, "riavvia")) return riavvia(corpo, o);
  return 0;
}
