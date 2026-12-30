/* Il gestore file: sfoglia, pesa, crea, rinomina, copia, sposta, elimina. Lo scambio con telefono e PC sta in scambio.c, la ricerca e le anteprime in guarda.c.
   Si scrive solo in /data e sui dischi collegati, mai nei file di sistema, nei programmi di servizio o al posto di un'app installata. Ogni richiesta è ricontrollata qui.
   Dalla TV si usa subito; da fuori serve una chiave, che si ottiene una volta col codice mostrato sulla TV. Eliminare chiede sempre un codice suo. */
#include "file.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>
#define PEZZO (4u << 20)
#define MAX_VOCI 4000
static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER;
static volatile int CHIUDO; int chiudo(void) { return CHIUDO; }
static time_t RICEVO; /* un file sta arrivando da telefono o PC: quando si è mosso l'ultima volta. Fermo da due minuti, lascia il posto */
const char *perche(int e) {
  switch (e) {
    case ENOSPC: return "spazio"; case EFBIG: return "troppo_grande"; case EROFS: case EACCES: case EPERM: return "permesso"; case EIO: return "disco";
    case ENOENT: return "sparito"; case EEXIST: case ENOTEMPTY: return "esiste"; case ENAMETOOLONG: case EINVAL: return "nome"; case EBUSY: return "in_uso"; default: return "errore";
  }
}
/* un altro programma che sta guardando una cartella la tiene occupata per un attimo (visto sulla console il 29/12): si riprova, senza arrendersi subito */
static int ancora(int *giri) { if (errno != EBUSY || CHIUDO || ++*giri > 15) return 0; usleep(200000); return 1; }
int muovi(const char *da, const char *a) { int g = 0, r; while ((r = rename(da, a)) && ancora(&g)) { } return r; }
int dice(Testo *o, int stato, const char *e) { t_f(o, "{\"errore\":\"%s\"}", e); return stato; }
/* --- dove si può guardare e dove si può scrivere --- */
/* p è q, o sta dentro q. Maiuscole e minuscole contano uguale: sui dischi exFAT sono lo stesso file */
static int sotto(const char *p, const char *q) { size_t n = strlen(q); return !strncasecmp(p, q, n) && (!p[n] || p[n] == '/'); }
int uguale(const char *p, const char *q) { return strlen(p) == strlen(q) && sotto(p, q); }
int pulita(const char *p) {
  size_t n = strlen(p); if (p[0] != '/' || n < 2 || n > 900 || p[n - 1] == '/') return 0;
  for (const char *c = p; *c; c++) { if ((unsigned char)*c < 32 || *c == 127) return 0; if (*c == '/' && (c[1] == '/' || (c[1] == '.' && (!c[2] || c[2] == '/' || (c[2] == '.' && (!c[3] || c[3] == '/')))))) return 0; }
  return 1;
}
int zona(const char *p, size_t *l) { /* 2 si scrive, 1 si guarda soltanto, 0 niente; l = quanto è lunga la radice */
  static const char *const V[] = {"/data", "/user", "/system", "/system_ex", "/system_data", "/mnt"};
  if ((!strncmp(p, "/mnt/usb", 8) || !strncmp(p, "/mnt/ext", 8)) && p[8] >= '0' && p[8] <= '9' && (!p[9] || p[9] == '/')) { *l = 9; return 2; }
  for (int i = 0; i < 6; i++) { size_t n = strlen(V[i]); if (!strncmp(p, V[i], n) && (!p[n] || p[n] == '/')) { *l = n; return i ? 1 : 2; } }
  return 0;
}
/* i programmi che tengono in piedi l'homebrew, e i giochi che la PS5 installa sui dischi esterni */
int servizio(const char *p) {
  static const char *const S[] = {"/data/pldmgr", "/data/shadowmount", "/data/plancia", "/data/nanodns", "/data/elnino_autoloader", "/data/.kstuff_noautomount"};
  for (int i = 0; i < 6; i++) if (sotto(p, S[i])) return 1;
  return !strncmp(p, "/mnt/ext", 8) && p[8] && sotto(p + 9, "/user");
}
int montato(const char *p, size_t l) { /* un disco scollegato lascia la sua cartella vuota: lì non si scrive */
  char r[LUNGO], a[LUNGO]; struct stat s, m; snprintf(r, sizeof r, "%.*s", (int)l, p); if (!percorso(a, sizeof a, r) || stat(a, &s) || !S_ISDIR(s.st_mode)) return 0;
  if (l != 9) return 1;
#ifdef PC
  (void)m; return 1;
#else
  return percorso(a, sizeof a, "/mnt") && !stat(a, &m) && s.st_dev != m.st_dev;
#endif
}
/* nessun collegamento lungo la strada: un collegamento in /data potrebbe portare nei file di sistema */
static int diretta(const char *p, size_t l) {
  char r[LUNGO], a[LUNGO], *x, *y; int ok = 0; snprintf(r, sizeof r, "%.*s", (int)l, p); if (!percorso(a, sizeof a, r) || !(x = realpath(a, NULL))) return 0;
  if (percorso(a, sizeof a, p) && (y = realpath(a, NULL))) { size_t n = strlen(x); ok = !strncmp(x, y, n) && uguale(y + n, p + l); free(y); }
  free(x); return ok;
}
const char *cartella_ok(const char *p) { /* ci si può mettere qualcosa dentro? */
  size_t l; char a[LUNGO]; struct stat s; if (!pulita(p)) return "percorso"; if (zona(p, &l) != 2) return "sistema"; if (servizio(p)) return "protetto"; if (!montato(p, l)) return "scollegato";
  if (!percorso(a, sizeof a, p) || (p[l] ? lstat(a, &s) : stat(a, &s))) return "sparito"; /* la radice stessa può essere un collegamento, fatto dalla PS5 */
  return !diretta(p, l) || !S_ISDIR(s.st_mode) ? "collegamento" : NULL;
}
/* il rapporto con le app installate: 1 è la sua origine o la contiene, 2 sta dentro la sua origine */
static int rapporto(const Origini *o, const char *p, const char **id) { for (int k = 1; k < 3; k++) for (int i = 0; i < o->n; i++) if (k == 1 ? sotto(o->o[i].via, p) : sotto(p, o->o[i].via)) { *id = o->o[i].id; return k; } return 0; }
static const char *voce_ok(const char *p, const Origini *o) { /* si può rinominare, spostare o eliminare? */
  size_t l; char su[LUNGO], a[LUNGO]; struct stat s; const char *id;
  if (!pulita(p)) return "percorso";
  if (zona(p, &l) != 2) return "sistema";
  if (!p[l] || uguale(p, "/data/homebrew")) return "contenitore";
  if (servizio(p)) return "protetto";
  if (!montato(p, l)) return "scollegato";
  snprintf(su, sizeof su, "%s", p); *strrchr(su, '/') = 0; if (!diretta(su, l)) return "collegamento";
  if (!percorso(a, sizeof a, p) || lstat(a, &s)) return "sparito";
  if (o->n < 0) return "incerto";
  return rapporto(o, p, &id) == 1 ? "installata" : NULL;
}
Origini *leggi_origini(void) { Origini *o = calloc(1, sizeof *o); if (o) o->n = origini(o->o, 256); return o; }
int nome_ok(const char *n) { /* un nome nuovo che vada bene anche su exFAT */
  size_t l = strlen(n); if (!l || l > 200 || n[0] == ' ' || n[l - 1] == ' ' || n[l - 1] == '.') return 0;
  for (const char *c = n; *c; c++) if ((unsigned char)*c < 32 || *c == 127 || strchr("/\\:*?\"<>|", *c)) return 0;
  return 1;
}
int torna(const char *n) { char b[LUNGO]; Testo t = {0}; t_js(&t, n); int ok = t.s && !t.rotto && json_prendi(t.s, t.n, (const char *const[]){NULL}, b, sizeof b) && !strcmp(b, n); free(t.s); return ok; } /* il nome arriva alla pagina e torna uguale? */
/* --- girare un albero: una cartella si legge tutta e si richiude prima di scendere; un altro disco montato dentro ferma tutto --- */
typedef struct { dev_t disco; Visita f; void *x; volatile int *basta; int tollera, saltati; } Giro;
static char *nomi(const char *p, size_t *n) { /* i nomi di una cartella, uno dopo l'altro, con lo zero in fondo */
  DIR *d = opendir(p); if (!d) return NULL; Testo t = {0}; errno = 0;
  for (struct dirent *e; (e = readdir(d));) if (strcmp(e->d_name, ".") && strcmp(e->d_name, "..")) t_piu(&t, e->d_name, strlen(e->d_name) + 1);
  closedir(d); if (t.rotto) { free(t.s); return NULL; }
  *n = t.n; return t.s ? t.s : calloc(1, 1);
}
static const char *gira(char *p, size_t max, int fondo, Giro *g) {
  struct stat s; const char *e; if (*g->basta || CHIUDO == 2) return "fermato"; if (fondo > 100) return "profondo";
  if (lstat(p, &s)) return perche(errno);
  if (s.st_dev != g->disco) { if (g->tollera) return NULL; return "altro_disco"; }
  if (!S_ISDIR(s.st_mode)) return g->f(p, &s, 0, g->x);
  if ((e = g->f(p, &s, 1, g->x))) return e;
  size_t n, l = strlen(p); char *z = nomi(p, &n); if (!z) { if (!g->tollera) return perche(errno); g->saltati++; return NULL; }
  for (size_t i = 0; i < n && !e; i += strlen(z + i) + 1) {
    if (l + 2 + strlen(z + i) > max) { if (g->tollera) { g->saltati++; continue; } e = "nome"; break; }
    p[l] = '/'; strcpy(p + l + 1, z + i); e = gira(p, max, fondo + 1, g); p[l] = 0; if (e && g->tollera && strcmp(e, "fermato")) { g->saltati++; e = NULL; }
  }
  free(z); return e ? e : g->f(p, &s, 2, g->x);
}
const char *percorri(const char *p, Visita f, void *x, volatile int *basta, int tollera, int *saltati) {
  char b[LUNGO * 2]; struct stat s; snprintf(b, sizeof b, "%s", p); if (lstat(b, &s)) return perche(errno);
  Giro g = {s.st_dev, f, x, basta, tollera, 0}; const char *e = gira(b, sizeof b, 0, &g); if (saltati) *saltati = g.saltati; return e;
}
typedef struct { int64_t byte; int file, altri; } Conto;
static const char *conta(const char *p, const struct stat *s, int dove, void *x) { (void)p; Conto *c = x; if (!dove) { if (S_ISREG(s->st_mode)) c->byte += s->st_size, c->file++; else c->altri++; } return NULL; }
/* --- pesi delle cartelle: un filo solo le misura, solo quelle che qualcuno sta guardando --- */
static struct { char *via; uint32_t h; int64_t b; int parz; time_t t; } PESI[1024]; static int NP, PROSSIMO;
static struct { char via[LUNGO]; time_t t; } VUOLE[4]; static int FILI, BILANCIA;
static uint32_t impronta(const char *s) { uint32_t h = 2166136261u; for (; *s; s++) h = (h ^ (uint8_t)*s) * 16777619u; return h; }
static int peso(const char *via, int64_t *b, int *parz) { uint32_t h = impronta(via); time_t ora = time(NULL); for (int i = 0; i < NP; i++) if (PESI[i].h == h && PESI[i].via && !strcmp(PESI[i].via, via) && ora - PESI[i].t < 600) { *b = PESI[i].b; *parz = PESI[i].parz; return 1; } return 0; }
void dimentica(void) { pthread_mutex_lock(&M); for (int i = 0; i < NP; i++) { free(PESI[i].via); PESI[i].via = NULL; } NP = PROSSIMO = 0; pthread_mutex_unlock(&M); }
static volatile int LASCIA; static char SOPRA[LUNGO];
static int guardata(const char *via) { for (int i = 0; i < 4; i++) if (time(NULL) - VUOLE[i].t < 6 && !strcmp(VUOLE[i].via, via)) return 1; return 0; }
static const char *pesa(const char *p, const struct stat *s, int dove, void *x) { if (dove == 1) { pthread_mutex_lock(&M); if (!guardata(SOPRA)) LASCIA = 1; pthread_mutex_unlock(&M); } return conta(p, s, dove, x); }
static void *bilancia(void *z) {
  (void)z;
  while (!CHIUDO) {
    char su[LUNGO] = ""; time_t m = 0; pthread_mutex_lock(&M); for (int i = 0; i < 4; i++) if (time(NULL) - VUOLE[i].t < 6 && VUOLE[i].t > m) { m = VUOLE[i].t; memcpy(su, VUOLE[i].via, sizeof su); } pthread_mutex_unlock(&M);
    char a[LUNGO]; size_t n; char *l = su[0] && percorso(a, sizeof a, su) ? nomi(a, &n) : NULL; int fatto = 0; if (!l) { usleep(200000); continue; }
    for (size_t i = 0; i < n && !CHIUDO; i += strlen(l + i) + 1) {
      char v[LUNGO], w[LUNGO]; struct stat s; int64_t b; int parz; if (snprintf(v, sizeof v, "%s/%s", su, l + i) >= (int)sizeof v || !percorso(w, sizeof w, v) || lstat(w, &s) || !S_ISDIR(s.st_mode)) continue;
      pthread_mutex_lock(&M); int c_e = peso(v, &b, &parz), vuole = guardata(su); memcpy(SOPRA, su, sizeof su); LASCIA = 0; pthread_mutex_unlock(&M); if (!vuole) break; if (c_e) continue;
      Conto c = {0}; int salti = 0; const char *e = percorri(w, pesa, &c, &LASCIA, 1, &salti); if (e && !strcmp(e, "fermato")) break; fatto = 1;
      pthread_mutex_lock(&M); int k = PROSSIMO; PROSSIMO = (PROSSIMO + 1) % 1024; if (NP < 1024) NP = k + 1 > NP ? k + 1 : NP; free(PESI[k].via); PESI[k].via = strdup(v); PESI[k].h = impronta(v); PESI[k].b = c.byte; PESI[k].parz = e || salti; PESI[k].t = time(NULL); pthread_mutex_unlock(&M);
    }
    free(l); if (!fatto) usleep(300000);
  }
  pthread_mutex_lock(&M); FILI--; pthread_mutex_unlock(&M); return NULL;
}
void filo_fine(void) { pthread_mutex_lock(&M); FILI--; pthread_mutex_unlock(&M); }
int filo(void *(*f)(void *)) { pthread_t p; pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setstacksize(&a, 2 << 20); pthread_attr_setdetachstate(&a, PTHREAD_CREATE_DETACHED); pthread_mutex_lock(&M); FILI++; pthread_mutex_unlock(&M); int e = pthread_create(&p, &a, f, NULL); if (e) { pthread_mutex_lock(&M); FILI--; pthread_mutex_unlock(&M); } return e; }
/* --- i nomi delle app, per dire di chi è una cartella e per riconoscere gli avanzi --- */
static struct { char id[10], nome[200], segno[64]; } *NOTI; static int NNOTI;
static void segno(const char *s, char *o, size_t m) { size_t n = 0; for (; *s && n + 1 < m; s++) { char c = *s >= 'A' && *s <= 'Z' ? (char)(*s + 32) : *s; if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) o[n++] = c; } o[n] = 0; }
void file_titoli(const Console *c) {
  int n = 0; void *z = calloc((size_t)(c->n * 2 + c->np * 2 + 1), sizeof *NOTI); if (!z) return; pthread_mutex_lock(&M); free(NOTI); NOTI = z;
  for (int i = 0; i < c->n; i++) for (int k = 0; k < 2; k++, n++) { const char *t = k && c->t[i].en[0] ? c->t[i].en : c->t[i].nome; memcpy(NOTI[n].id, c->t[i].id, 10); snprintf(NOTI[n].nome, sizeof NOTI[n].nome, "%s", c->t[i].nome); segno(t, NOTI[n].segno, sizeof NOTI[n].segno); }
  for (int i = 0; i < c->np; i++) for (int k = 0; k < 2; k++, n++) segno(k ? c->p[i].nome : c->p[i].id[0] ? c->p[i].id : c->p[i].posto, NOTI[n].segno, sizeof NOTI[n].segno);
  NNOTI = n; pthread_mutex_unlock(&M);
}
static void nome_app(const char *id, Testo *o) { char n[200]; snprintf(n, sizeof n, "%s", id); pthread_mutex_lock(&M); for (int i = 0; i < NNOTI; i++) if (NOTI[i].id[0] && !strcmp(NOTI[i].id, id)) { memcpy(n, NOTI[i].nome, sizeof n); break; } pthread_mutex_unlock(&M); t_js(o, n); }
typedef struct { struct { char s[64], n[200]; } v[256]; int n; } Passati;
static void passato(void *x, const char *id, const char *nome) { Passati *p = x; (void)id; if (p->n < 256) { segno(nome, p->v[p->n].s, 64); snprintf(p->v[p->n].n, 200, "%s", nome); if (strlen(p->v[p->n].s) > 2) p->n++; } }
static void avanzo(Testo *o, int *n, const char *via, char tipo, const char *nome) { t_f(o, "%s{\"via\":", (*n)++ ? "," : ""); t_js(o, via); t_f(o, ",\"tipo\":\"%c\",\"di\":", tipo); t_js(o, nome); t_f(o, "}"); }
static void avanzi(Testo *o, const Origini *og) { /* r: porta il nome di un'app rimossa; n: cartella di un'app che non è installata. Sono indizi: decide chi guarda */
  int q = 0; pthread_mutex_lock(&M); int pronto = NNOTI; pthread_mutex_unlock(&M); if (!pronto) return; Passati *ps = calloc(1, sizeof *ps); char a[LUNGO], v[LUNGO]; size_t n; char *l; const char *id; if (ps) titoli_passati(passato, ps);
  if (og->n >= 0 && ps && percorso(a, sizeof a, "/data") && (l = nomi(a, &n))) {
    for (size_t i = 0; i < n; i += strlen(l + i) + 1) {
      char s[64]; struct stat z; segno(l + i, s, sizeof s); snprintf(v, sizeof v, "/data/%s", l + i); int k = -1; for (int j = 0; j < ps->n && k < 0; j++) if (!strcmp(ps->v[j].s, s)) k = j;
      if (k < 0 || servizio(v) || rapporto(og, v, &id) || !torna(l + i) || !percorso(a, sizeof a, v) || lstat(a, &z) || !S_ISDIR(z.st_mode)) continue;
      int vivo = 0; pthread_mutex_lock(&M); for (int j = 0; j < NNOTI; j++) vivo |= !strcmp(NOTI[j].segno, s); pthread_mutex_unlock(&M); if (!vivo) avanzo(o, &q, v, 'r', ps->v[k].n);
    }
    free(l);
  }
  for (int d = -1; og->n >= 0 && d < 16; d++) {
    char b[32]; if (d < 0) snprintf(b, sizeof b, "/data/homebrew"); else snprintf(b, sizeof b, "/mnt/%s%d/homebrew", d < 8 ? "usb" : "ext", d % 8); size_t r; if (!zona(b, &r) || !montato(b, r) || !percorso(a, sizeof a, b) || !(l = nomi(a, &n))) continue;
    for (size_t i = 0; i < n; i += strlen(l + i) + 1) {
      char t[300], *j; size_t m; if (snprintf(v, sizeof v, "%s/%s", b, l + i) > 800 || rapporto(og, v, &id) || !torna(l + i)) continue;
      char f[LUNGO + 24]; snprintf(f, sizeof f, "%s/sce_sys/param.json", v); if (!(j = (char *)leggi_file(f, 1 << 20, &m))) continue;
      if (!json_prendi(j, m, (const char *const[]){"localizedParameters", "en-US", "titleName", NULL}, t, sizeof t)) { char lg[24]; json_prendi(j, m, (const char *const[]){"localizedParameters", "defaultLanguage", NULL}, lg, sizeof lg); if (!lg[0] || !json_prendi(j, m, (const char *const[]){"localizedParameters", lg, "titleName", NULL}, t, sizeof t)) snprintf(t, sizeof t, "%.200s", l + i); }
      avanzo(o, &q, v, 'n', t); free(j);
    }
    free(l);
  }
  free(ps);
}
/* --- il lavoro in corso: uno alla volta --- */
enum { NIENTE, CONTO, LAVORO, FINISCO, FATTO = 5, FALLITO, FERMATO };
static struct { char tipo, da[LUNGO], a[LUNGO], errore[24]; int fase, numero, file, n, fatte; int64_t totale, liberati; Voce *v; } L; static volatile int64_t FATTI; static volatile int FERMA;
#define LAVORA (L.fase >= CONTO && L.fase <= FINISCO)
#define ARRIVA (RICEVO && time(NULL) - RICEVO < 120)
int file_attivo(void) { pthread_mutex_lock(&M); int r = LAVORA || ARRIVA; pthread_mutex_unlock(&M); return r; }
int ricevo_prendi(void) { pthread_mutex_lock(&M); int r = !CHIUDO && !LAVORA && !ARRIVA; if (r) RICEVO = time(NULL); pthread_mutex_unlock(&M); return r; }
int ricevo_tocca(void) { pthread_mutex_lock(&M); int r = RICEVO != 0; if (r) RICEVO = time(NULL); pthread_mutex_unlock(&M); return r; }
void ricevo_lascia(void) { pthread_mutex_lock(&M); RICEVO = 0; pthread_mutex_unlock(&M); }
static void fase(int f, const char *e) { pthread_mutex_lock(&M); L.fase = f; snprintf(L.errore, sizeof L.errore, "%s", e ? e : ""); pthread_mutex_unlock(&M); }
const char *togli(const char *p, const struct stat *s, int dove, void *x) { if (!dove && x) FATTI += S_ISREG(s->st_mode) ? s->st_size : 0; if (dove == 1) return NULL; int g = 0, r; while ((r = dove ? rmdir(p) : unlink(p)) && ancora(&g)) { } return r ? perche(errno) : NULL; }
typedef struct { size_t da; char a[LUNGO * 2]; size_t l; uint8_t *b; int sicuro; } Copia;
static void data(const char *p, const struct stat *s) { struct timeval t[2] = {{s->st_mtime, 0}, {s->st_mtime, 0}}; utimes(p, t); }
static const char *copia(const char *p, const struct stat *s, int dove, void *x) {
  Copia *c = x; if (c->l + strlen(p + c->da) >= sizeof c->a) return "nome"; strcpy(c->a + c->l, p + c->da);
  if (dove == 1) return mkdir(c->a, 0777) ? perche(errno) : chmod(c->a, (s->st_mode & 0777) | 0700) && errno != EPERM && errno != EINVAL ? perche(errno) : NULL;
  if (dove == 2) { data(c->a, s); return NULL; }
  if (!S_ISREG(s->st_mode)) return "collegamento";
  int f = open(p, O_RDONLY); if (f < 0) return perche(errno); int g = open(c->a, O_WRONLY | O_CREAT | O_EXCL, 0666); if (g < 0) { int e = errno; close(f); return perche(e); }
  const char *e = NULL; int64_t n = 0;
  while (!e) {
    if (FERMA) { e = "fermato"; break; }
    ssize_t k = read(f, c->b, PEZZO); if (k < 0) { if (errno == EINTR) continue; e = perche(errno); } if (k <= 0) break;
    for (ssize_t i = 0; i < k && !e;) { ssize_t w = write(g, c->b + i, (size_t)(k - i)); if (w < 0 && errno == EINTR) continue; if (w <= 0) e = perche(w ? errno : ENOSPC); else i += w, n += w, FATTI += w; }
  }
  struct stat z; if (!e && (c->sicuro || n > 1 << 20) && fsync(g)) e = perche(errno);
  if (!e && (n != s->st_size || fstat(g, &z) || z.st_size != n)) e = "cambiato"; /* il file è cambiato mentre lo copiavo */
  if (!e) (void)!fchmod(g, s->st_mode & 0777);
  if (close(g) && !e) e = perche(errno);
  close(f); if (!e) data(c->a, s); return e;
}
/* si copia in una cartella d'appoggio sullo stesso disco e si mette a posto solo alla fine: una copia a metà non sembra mai finita, né qui né a ShadowMountPlus */
int appoggio_via(const char *dest, char *o, size_t m, const char *nome) { size_t l; char r[LUNGO]; if (zona(dest, &l) != 2) return 0; snprintf(r, sizeof r, "%.*s%s%s", (int)l, dest, l == 5 ? "/plancia/" : "/.plancia-", nome); return percorso(o, m, r); }
const char *appoggio(const char *dest, char *o, size_t m, const char *nome) {
  size_t l; char a[LUNGO]; struct stat s; int no = 0; volatile int mai = 0; if (zona(dest, &l) != 2) return "sistema";
  if (l == 5) { if (!percorso(a, sizeof a, "/data/plancia")) return "nome"; if (mkdir(a, 0777) && errno != EEXIST) return perche(errno); if (lstat(a, &s) || !S_ISDIR(s.st_mode)) return "collegamento"; }
  if (!appoggio_via(dest, o, m, nome)) return "nome";
  if (!lstat(o, &s)) { if (!S_ISDIR(s.st_mode)) return "collegamento"; const char *e = percorri(o, togli, NULL, &mai, 0, &no); if (e) return e; }
  return mkdir(o, 0777) ? perche(errno) : NULL;
}
/* una voce per volta; i conti e lo spazio sono già stati controllati per tutte */
static const char *porta(char tipo, const Voce *v) {
  char p[LUNGO], d[LUNGO], t[LUNGO]; struct stat w; volatile int mai = 0; int64_t prima = FATTI; const char *e; if (!percorso(p, sizeof p, v->da) || !percorso(d, sizeof d, v->a)) return "nome";
  if (!lstat(d, &w)) return "esiste";
  if (v->rinomina) { fase(FINISCO, NULL); if (muovi(p, d)) return perche(errno); FATTI += v->byte; return NULL; }
  Copia *q = calloc(1, sizeof *q); if (!q || !(q->b = malloc(PEZZO))) { free(q); return "memoria"; }
  if (!(e = appoggio(v->a, t, sizeof t, "copia"))) {
    snprintf(q->a, sizeof q->a, "%s%s", t, strrchr(v->a, '/')); q->l = strlen(q->a); q->da = strlen(p); q->sicuro = tipo == 's'; fase(LAVORO, NULL); e = percorri(p, copia, q, &FERMA, 0, NULL); q->a[q->l] = 0;
    if (!e && FATTI - prima != v->byte) e = "cambiato";
    if (!e) { fase(FINISCO, NULL); if (!lstat(d, &w)) e = "esiste"; else if (muovi(q->a, d)) e = perche(errno); }
    if (e) percorri(t, togli, NULL, &mai, 0, NULL); else rmdir(t);
    if (!e && tipo == 's' && percorri(p, togli, NULL, &mai, 0, NULL)) e = "resta_origine";
  }
  free(q->b); free(q); return e;
}
static void *lavora(void *z) {
  (void)z; pthread_mutex_lock(&M); char tipo = L.tipo; Voce *v = L.v; int n = L.n; L.v = NULL; pthread_mutex_unlock(&M);
  char p[LUNGO], su[LUNGO], uno[LUNGO]; struct stat s, w; int64_t libero = 0, dopo = 0, tot, totale = 0, serve = 0; int file = 0; const char *e = NULL; FATTI = 0;
  for (int i = 0; i < n && !e; i++) { /* prima si conta tutto: se una voce non va, non se ne tocca nessuna */
    Conto c = {0}; e = percorso(p, sizeof p, v[i].da) ? percorri(p, conta, &c, &FERMA, 0, NULL) : "nome"; v[i].byte = c.byte; totale += c.byte; file += c.file;
    if (!e && tipo != 'e') {
      if (!percorso(su, sizeof su, v[i].a)) e = "nome"; else { *strrchr(su, '/') = 0; if (lstat(p, &s) || lstat(su, &w)) e = perche(errno); else if (!(v[i].rinomina = tipo == 's' && s.st_dev == w.st_dev)) { serve += c.byte; if (c.altri) e = "collegamento"; } }
    }
    if (e) { pthread_mutex_lock(&M); memcpy(L.da, v[i].da, LUNGO); memcpy(L.a, v[i].a, LUNGO); pthread_mutex_unlock(&M); }
  }
  pthread_mutex_lock(&M); L.totale = totale; L.file = file; pthread_mutex_unlock(&M);
  if (!e && (tipo == 'e' ? percorso(su, sizeof su, v[0].da) : percorso(su, sizeof su, v[0].a))) { *strrchr(su, '/') = 0; int no = (tipo == 'e' ? spazio_fisico : spazio_disco)(su, &libero, &tot) < 0; if (tipo != 'e' && serve && !no && serve + MARGINE(v[0].a) > libero) e = "spazio"; }
  for (int i = 0; i < n && !e; i++) {
    pthread_mutex_lock(&M); memcpy(L.da, v[i].da, LUNGO); memcpy(L.a, v[i].a, LUNGO); pthread_mutex_unlock(&M);
    if (i && FERMA) e = "fermato"; else if (tipo != 'e') e = porta(tipo, v + i); else { fase(LAVORO, NULL); e = percorso(uno, sizeof uno, v[i].da) ? percorri(uno, togli, &s, &FERMA, 0, NULL) : "nome"; /* solo qui i byte tolti sono il lavoro, non una pulizia */ if (e && FATTI) e = !strcmp(e, "fermato") ? e : "a_meta"; }
    if (!e) { pthread_mutex_lock(&M); L.fatte = i + 1; pthread_mutex_unlock(&M); }
  }
  if (tipo == 'e' && FATTI) { sleep(1); spazio_fisico(su, &dopo, &tot); pthread_mutex_lock(&M); L.liberati = dopo > libero ? dopo - libero : 0; pthread_mutex_unlock(&M); }
  free(v); dimentica(); fase(!e ? FATTO : !strcmp(e, "fermato") ? FERMATO : FALLITO, e); rileggi(); pthread_mutex_lock(&M); FILI--; pthread_mutex_unlock(&M); return NULL;
}
static int avvia(char tipo, Voce *v, int n, Testo *o) { /* da qui v è suo */
  if (rimuovi_attiva()) { free(v); return dice(o, 409, "occupato"); }
  pthread_mutex_lock(&M); if (CHIUDO || LAVORA || ARRIVA) { pthread_mutex_unlock(&M); free(v); return dice(o, 409, "occupato"); }
  RICEVO = 0;
  int k = L.numero + 1; memset(&L, 0, sizeof L); L.numero = k; L.tipo = tipo; L.v = v; L.n = n; memcpy(L.da, v->da, LUNGO); memcpy(L.a, v->a, LUNGO); L.fase = CONTO; FATTI = 0; FERMA = 0; pthread_mutex_unlock(&M);
  if (filo(lavora)) { pthread_mutex_lock(&M); free(L.v); L.v = NULL; pthread_mutex_unlock(&M); fase(FALLITO, "memoria"); return dice(o, 500, "memoria"); }
  t_f(o, "{\"numero\":%d}", k); return 202;
}
static int stato(Testo *o) {
  pthread_mutex_lock(&M); t_f(o, "{\"numero\":%d,\"tipo\":\"%c\",\"fase\":%d,\"fatti\":%lld,\"totale\":%lld,\"file\":%d,\"n\":%d,\"fatte\":%d,\"liberati\":%lld,\"errore\":\"%s\",\"da\":", L.numero, L.tipo ? L.tipo : '-', L.fase, (long long)FATTI, (long long)L.totale, L.file, L.n, L.fatte, (long long)L.liberati, L.errore); t_js(o, L.da); t_f(o, ",\"a\":"); t_js(o, L.a); t_f(o, "}"); pthread_mutex_unlock(&M); return 200;
}
/* --- codici: uno per aprire i file da un altro dispositivo, uno per ogni eliminazione --- */
typedef struct { char c[8], id[LUNGO]; int sbagli; time_t scade, fermo, dato; } Codice;
static Codice ABBINA, ELIMINA; static char CHIAVI[16][33]; static int NC;
static int codice_dai(Codice *k, const char *id, char o[8]) { /* 0 fatto, 1 lo stesso di poco fa, -1 fermo, -2 non riesco */
  time_t t = time(NULL); int r = 0; pthread_mutex_lock(&M); if (t < k->fermo) r = -1; else if (k->c[0] && t < k->scade && t - k->dato < 10 && !strcmp(k->id, id)) r = 1; else if (nuovo_codice(k->c)) { k->c[0] = 0; r = -2; } else { snprintf(k->id, sizeof k->id, "%s", id); k->sbagli = 0; k->dato = t; k->scade = t + 180; }
  memcpy(o, k->c, 8); pthread_mutex_unlock(&M); return r;
}
static int codice_prova(Codice *k, const char *id, const char *c, Testo *o) { /* 0 giusto, e non vale più */
  int e = 0; pthread_mutex_lock(&M); time_t t = time(NULL);
  if (t < k->fermo) e = 429; else if (!k->c[0] || strcmp(k->id, id) || t > k->scade) e = 410; else if (strcmp(k->c, c)) { e = 403; if (++k->sbagli >= 5) { k->c[0] = 0; k->fermo = t + 60; e = 429; } } else memset(k->c, 0, sizeof k->c);
  pthread_mutex_unlock(&M); return e ? dice(o, e, e == 410 ? "scaduta" : e == 429 ? "troppi" : "sbagliato") : 0;
}
static int abbina(const char *c, Testo *o) {
  char n[8]; int r; if (!c[0]) { r = codice_dai(&ABBINA, "file", n); if (r < 0) return r == -1 ? dice(o, 429, "troppi") : dice(o, 500, "codice"); if (!r) { char a[64]; snprintf(a, sizeof a, "Plancia: %s", n); notifica(a); } t_f(o, "{}"); return 200; }
  if ((r = codice_prova(&ABBINA, "file", c, o))) return r;
  char h[33]; if (a_caso(h)) return dice(o, 500, "codice"); pthread_mutex_lock(&M); memcpy(CHIAVI[NC++ % 16], h, 33); pthread_mutex_unlock(&M); t_f(o, "{\"chiave\":\"%s\"}", h); return 200;
}
int file_chiave(const char *k) { int r = 0; if (strlen(k) == 32) { pthread_mutex_lock(&M); for (int i = 0; i < 16; i++) r |= !strcmp(CHIAVI[i], k); pthread_mutex_unlock(&M); } return r; }
/* --- elenco --- */
/* una voce, senza le graffe: nome, tipo, peso, data, di che app è e perché non si tocca */
void voce(Testo *o, const char *v, int c, int64_t b, int parz, int64_t t, int scrivi, const Origini *og) {
  const char *n = strrchr(v, '/') + 1, *id; t_f(o, "\"n\":"); t_js(o, n); t_f(o, ",\"c\":%d,\"b\":%lld,\"t\":%lld", c, (long long)b, (long long)t); if (parz) t_f(o, ",\"p\":1");
  int r = og->n > 0 ? rapporto(og, v, &id) : 0; if (r == 1) { t_f(o, ",\"id\":\"%s\",\"app\":", id); nome_app(id, o); }
  const char *f = !torna(n) ? "nome" : !scrivi ? "sistema" : r == 1 ? "installata" : servizio(v) ? "protetto" : uguale(v, "/data/homebrew") ? "contenitore" : NULL; if (f) t_f(o, ",\"k\":\"%s\"", f);
}
static void posti(Testo *o, const Origini *og) { /* la prima schermata: i dischi, il sistema, gli avanzi */
  t_f(o, "{\"via\":\"\",\"scrivi\":false,\"posti\":["); int q = 0; char v[24], a[LUNGO]; int64_t l, t;
  for (int i = 0; i < 22; i++) {
    if (!i) strcpy(v, "/data"); else if (i < 9) snprintf(v, sizeof v, "/mnt/usb%d", i - 1); else if (i < 17) snprintf(v, sizeof v, "/mnt/ext%d", i - 9); else strcpy(v, ((const char *const[]){"/user", "/system", "/system_ex", "/system_data", "/mnt"})[i - 17]);
    size_t r; int k = zona(v, &r); if (!montato(v, r) || !percorso(a, sizeof a, v)) continue; if (spazio_disco(a, &l, &t) < 0) l = t = -1;
    t_f(o, "%s{\"n\":\"%s\",\"scrivi\":%s,\"libero\":%lld,\"totale\":%lld}", q++ ? "," : "", v, k == 2 ? "true" : "false", (long long)l, (long long)t);
  }
  t_f(o, "],\"avanzi\":["); avanzi(o, og); t_f(o, "]}");
}
static int elenca(const char *via, int da, Testo *o) { /* da: quante voci saltare. Se ne danno MAX_VOCI per volta, "resto" dice quante ne mancano */
  Origini *og = leggi_origini(); if (!og) return dice(o, 500, "memoria"); if (!via[0]) { posti(o, og); free(og); return 200; }
  size_t l, n; char a[LUNGO], su[LUNGO], *z; int k; if (!pulita(via) || !(k = zona(via, &l))) { free(og); return dice(o, 403, "percorso"); }
  struct stat s; if (!percorso(a, sizeof a, via) || lstat(a, &s) || (via[l] && !S_ISDIR(s.st_mode)) || !montato(via, l) || !(z = nomi(a, &n))) { free(og); return dice(o, 404, "sparito"); }
  if (k == 2 && !via[l]) scambio_pulisci(via), prendi_pulisci(via);
  int misura = strcmp(via, "/mnt") != 0, scrivi = !cartella_ok(via), manca = 0, q = 0, resto = 0, viste = 0; const char *id; int64_t lib = -1, tot = -1; spazio_disco(a, &lib, &tot);
  if (misura) {
    pthread_mutex_lock(&M); int v = 0; for (int i = 0; i < 4; i++) { if (!strcmp(VUOLE[i].via, via)) { v = i; break; } if (VUOLE[i].t < VUOLE[v].t) v = i; } snprintf(VUOLE[v].via, LUNGO, "%s", via); VUOLE[v].t = time(NULL); int parti = !BILANCIA && !CHIUDO; if (parti) BILANCIA = 1; pthread_mutex_unlock(&M);
    if (parti && filo(bilancia)) BILANCIA = 0;
  }
  snprintf(su, sizeof su, "%s", via); if (via[l]) *strrchr(su, '/') = 0; else su[0] = 0;
  t_f(o, "{\"via\":"); t_js(o, via); t_f(o, ",\"su\":"); t_js(o, su); t_f(o, ",\"scrivi\":%s,\"libero\":%lld,\"totale\":%lld,\"di\":", scrivi ? "true" : "false", (long long)lib, (long long)tot); if (og->n > 0 && rapporto(og, via, &id) == 2) nome_app(id, o); else t_f(o, "null"); t_f(o, ",\"voci\":[");
  for (size_t i = 0; i < n; i += strlen(z + i) + 1) {
    char v[LUNGO], w[LUNGO]; int64_t b = 0; int parz = 0, dir; if (snprintf(v, sizeof v, "%s/%s", via, z + i) >= (int)sizeof v || !percorso(w, sizeof w, v) || lstat(w, &s)) continue;
    if (!strncmp(z + i, ".plancia-", 9) && via[l] == 0) continue; /* le mie cartelle d'appoggio */
    if (viste++ < da) continue;
    if (q >= MAX_VOCI) { resto++; continue; }
    dir = S_ISDIR(s.st_mode) ? 1 : S_ISREG(s.st_mode) ? 0 : 2; if (dir == 1) { pthread_mutex_lock(&M); int c = misura && peso(v, &b, &parz); pthread_mutex_unlock(&M); if (!c) b = -1, manca |= misura; } else b = s.st_size;
    t_f(o, "%s{", q++ ? "," : ""); voce(o, v, dir, b, parz, s.st_mtime, scrivi, og); t_f(o, "}");
  }
  t_f(o, "],\"resto\":%d,\"pesa\":%s}", resto, manca ? "true" : "false"); free(z); free(og); return 200;
}
/* --- le richieste --- */
int a_caso(char h[33]) { uint8_t b[16]; int f = open("/dev/urandom", O_RDONLY), ok = f >= 0 && read(f, b, 16) == 16; if (f >= 0) close(f); h[0] = 0; for (int i = 0; ok && i < 16; i++) snprintf(h + i * 2, 3, "%02x", b[i]); return !ok; }
const char *prendi_ok(const char *q) { size_t l; char a[LUNGO]; struct stat s; return !pulita(q) ? "percorso" : zona(q, &l) != 2 ? "sistema" : !q[l] ? "contenitore" : !montato(q, l) ? "scollegato" : !percorso(a, sizeof a, q) || lstat(a, &s) ? "sparito" : !diretta(q, l) ? "collegamento" : NULL; }
static int cifra(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }
int campo(const char *b, const char *k, char *o, size_t m) { /* corpo come nei moduli: a=1&b=2, con i % */
  size_t l = strlen(k), n = 0; o[0] = 0; while (strncmp(b, k, l) || b[l] != '=') { if (!(b = strchr(b, '&'))) return 0; b++; }
  for (b += l + 1; *b && *b != '&'; b++) { int c = (unsigned char)*b; if (c == '%') { int x = cifra(b[1]), y = x < 0 ? -1 : cifra(b[2]); if (y < 0 || !(x | y)) { o[0] = 0; return -1; } c = x << 4 | y; b += 2; } if (n + 1 >= m) { o[0] = 0; return -1; } o[n++] = (char)c; }
  o[n] = 0; return 1;
}
int unisci(char o[LUNGO], const char *su, const char *n) { return snprintf(o, LUNGO, "%s/%s", su, n) < 900; }
int c_e(const char *p) { char a[LUNGO]; struct stat s; return !percorso(a, sizeof a, p) || !lstat(a, &s); }
int presa(const Voce *v, int k, const char *p) { for (int i = 0; i < k; i++) if (uguale(v[i].a, p)) return 1; return 0; } /* già promessa a un'altra voce dello stesso gruppo */
int doppione(char o[LUNGO], const char *su, const char *n, const Voce *v, int k) { /* "gioco.zip" -> "gioco 2.zip" */
  const char *p = strrchr(n, '.'); size_t l = p && p > n && strlen(p) < 9 ? (size_t)(p - n) : strlen(n); char b[300];
  for (int i = 2; i < 100; i++) { snprintf(b, sizeof b, "%.*s %d%s", (int)(l > 180 ? 180 : l), n, i, n + l); if (!unisci(o, su, b)) return 0; if (!c_e(o) && !presa(v, k, o)) return 1; }
  return 0;
}
int file_servi(const char *verbo, const char *corpo, const char *chiave, int sulla_tv, Testo *o) {
  char via[LUNGO], a[LUNGO], x[LUNGO], r1[LUNGO], r2[LUNGO], cod[16]; const char *e = NULL; if (campo(corpo, "via", via, LUNGO) < 0 || campo(corpo, "a", a, LUNGO) < 0 || campo(corpo, "codice", cod, sizeof cod) < 0) return dice(o, 400, "percorso");
  if (!strcmp(verbo, "abbina")) return abbina(cod, o);
  if (!sulla_tv && !file_chiave(chiave)) return dice(o, 401, "chiave");
  if (!strcmp(verbo, "elenco")) { char d[12]; int k = campo(corpo, "da", d, sizeof d); if (k < 0 || strspn(d, "0123456789") != strlen(d) || strlen(d) > 7) return dice(o, 400, "percorso"); return elenca(via, atoi(d), o); }
  if (!strcmp(verbo, "lavoro")) return stato(o);
  if (!strcmp(verbo, "ferma")) { FERMA = 1; return stato(o); }
  int sc = scambio_servi(verbo, corpo, via, o); if (sc) return sc; if ((sc = prendi_servi(verbo, corpo, via, o)) || (sc = guarda_servi(verbo, corpo, via, o))) return sc;
  int copio = !strcmp(verbo, "copia"), sposto = !strcmp(verbo, "sposta"), nomino = !strcmp(verbo, "rinomina"), creo = !strcmp(verbo, "cartella"), butto = !strcmp(verbo, "elimina"); if (!copio && !sposto && !nomino && !creo && !butto) return dice(o, 404, "sconosciuto");
  if (file_attivo()) return dice(o, 409, "occupato");
  if (creo) { if ((e = cartella_ok(via))) return dice(o, 409, e); if (!nome_ok(a) || !unisci(x, via, a) || !torna(a)) return dice(o, 409, "nome"); if (servizio(x)) return dice(o, 409, "protetto"); if (c_e(x)) return dice(o, 409, "esiste"); if (!percorso(r1, sizeof r1, x) || mkdir(r1, 0777)) return dice(o, 409, perche(errno)); (void)!chmod(r1, 0777); t_f(o, "{\"fatto\":"); t_js(o, x); t_f(o, "}"); return 200; }
  Origini *og = leggi_origini(); if (!og) return dice(o, 500, "memoria"); const char *id = NULL, *male = NULL;
  if (nomino) {
    char su[LUNGO]; e = voce_ok(via, og); free(og); if (e) return dice(o, 409, e); snprintf(su, sizeof su, "%s", via); *strrchr(su, '/') = 0;
    if (!nome_ok(a) || !unisci(x, su, a) || !torna(a)) return dice(o, 409, "nome");
    if (servizio(x)) return dice(o, 409, "protetto");
    struct stat p, q; if (!percorso(r1, sizeof r1, via) || !percorso(r2, sizeof r2, x)) return dice(o, 409, "nome");
    if (!strcmp(via, x)) { t_f(o, "{\"fatto\":"); t_js(o, x); t_f(o, "}"); return 200; }
    if (!lstat(r2, &q) && !(uguale(via, x) && !lstat(r1, &p) && p.st_ino == q.st_ino && p.st_dev == q.st_dev)) return dice(o, 409, "esiste"); /* solo maiuscole diverse, su exFAT, è lo stesso file */
    if (muovi(r1, r2)) return dice(o, 409, perche(errno));
    dimentica(); rileggi(); t_f(o, "{\"fatto\":"); t_js(o, x); t_f(o, "}"); return 200;
  }
  /* una voce (via), o più voci della stessa cartella (via + nomi, uno per riga): si controllano tutte prima di toccarne una */
  int n = 0, tanti = 0; char *nn = malloc(MAX_NOMI); Voce *v = calloc(MAX_SCELTI, sizeof *v); if (!nn || !v) { free(nn); free(v); free(og); return dice(o, 500, "memoria"); }
  int k = campo(corpo, "nomi", nn, MAX_NOMI); if (k < 0) e = "troppe"; else if (!k) { snprintf(v[0].da, LUNGO, "%s", via); n = 1; }
  else {
    tanti = 1; if (!pulita(via)) e = "percorso";
    for (char *r = nn, *f; !e && *r; r = f) { f = r + strcspn(r, "\n"); if (*f) *f++ = 0; if (n >= MAX_SCELTI) e = "troppe"; else if (!*r || strchr(r, '/') || !unisci(v[n].da, via, r)) e = "percorso"; else { for (int i = 0; i < n; i++) if (uguale(v[i].da, v[n].da)) e = "percorso"; n++; } }
    if (!e && !n) e = "percorso";
  }
  char idc[10] = "";
  for (int i = 0; i < n && !e; i++) {
    const char *q = v[i].da; e = copio ? prendi_ok(q) : voce_ok(q, og);
    if (e) male = q; else if (!idc[0] && og->n > 0 && rapporto(og, q, &id) == 2) memcpy(idc, id, 10);
  }
  free(og); if (!e && !butto) e = cartella_ok(a);
  for (int i = 0; i < n && !e && !butto; i++) {
    const char *q = v[i].da, *base = strrchr(q, '/') + 1; int c = 0; char su[LUNGO]; snprintf(su, sizeof su, "%s", q); *strrchr(su, '/') = 0; char d[4];
    if (sotto(a, q)) e = "dentro_se"; else if (!unisci(v[i].a, a, base)) e = "nome"; else if (servizio(v[i].a)) e = "protetto"; else if (sposto && uguale(a, su)) e = "gia_qui"; else c = c_e(v[i].a) || presa(v, i, v[i].a);
    if (c && (campo(corpo, "doppio", d, sizeof d) != 1 || !doppione(v[i].a, a, base, v, i))) e = "esiste";
    if (e) male = q;
  }
  free(nn);
  if (e) { t_f(o, "{\"errore\":\"%s\"", e); if (tanti && male) { t_f(o, ",\"voce\":"); t_js(o, strrchr(male, '/') + 1); } t_f(o, "}"); free(v); return 409; }
  if (!butto) return avvia(copio ? 'c' : 's', v, n, o);
  char chi[LUNGO]; if (!tanti) snprintf(chi, sizeof chi, "%s", via); else { uint64_t h = 1469598103934665603ULL; for (int i = 0; i < n; i++) for (const char *q = v[i].da;; q++) { h = (h ^ (unsigned char)*q) * 1099511628211ULL; if (!*q) break; } snprintf(chi, sizeof chi, "%.900s\n%d %016llx", via, n, (unsigned long long)h); } /* il codice vale solo per questo gruppo */
  if (cod[0]) { int r = codice_prova(&ELIMINA, chi, cod, o); if (r) { free(v); return r; } return avvia('e', v, n, o); }
  char m[8]; int r = codice_dai(&ELIMINA, chi, m); if (r < 0) { free(v); return r == -1 ? dice(o, 429, "troppi") : dice(o, 500, "codice"); }
  t_f(o, "{\"codice\":"); if (sulla_tv) t_f(o, "\"%s\"", m); else t_f(o, "null"); t_f(o, ",\"di\":"); if (idc[0]) nome_app(idc, o); else t_f(o, "null"); t_f(o, "}");
  if (!sulla_tv && !r) { char t[256]; if (tanti) snprintf(t, sizeof t, "Plancia: %s\n%d x %.150s", m, n, via); else snprintf(t, sizeof t, "Plancia: %s\n%.150s", m, strrchr(via, '/') + 1); notifica(t); }
  free(v); return 200;
}
/* alla chiusura: una copia si ferma e si pulisce da sola, un'eliminazione confermata finisce */
void file_chiudi(void) {
  pthread_mutex_lock(&M); CHIUDO = 1; if (L.tipo != 'e') FERMA = 1; LASCIA = 1; pthread_mutex_unlock(&M); guarda_ferma(); scambio_chiudi();
  for (int i = 0; i < 6000; i++) { pthread_mutex_lock(&M); int n = FILI; pthread_mutex_unlock(&M); if (!n) break; usleep(50000); }
  guarda_fine(); dimentica(); pthread_mutex_lock(&M); free(NOTI); NOTI = NULL; NNOTI = 0; pthread_mutex_unlock(&M);
}
