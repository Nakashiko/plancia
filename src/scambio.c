/* Lo scambio di file con telefono e PC.
   Invio: i pezzi vanno subito sul disco, in una cartella d'appoggio; se la rete cade si riprende dal byte giusto. Al suo posto un file ci arriva solo quando sono arrivati tutti: mai sopra a un altro.
   Scarico: un file solo com'è, e si può riprendere; una cartella o più voci in uno zip senza compressione, scritto mentre parte. Si prende solo da dove si può anche copiare: mai dai file di sistema. */
#include "file.h"
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>
#include <zlib.h>
#define BUFFER (1u << 20)
#define MAX_INVIO 2000
#define MAX_ZIP 200000
#define FERMO 15 /* secondi senza un byte: la rete è caduta */
static pthread_mutex_t S = PTHREAD_MUTEX_INITIALIZER; /* si prende prima di quello di file.c, mai dopo */
static struct { char id[33], casa[LUNGO], file[LUNGO], vero[LUNGO * 2], guasto[24]; Voce *v; int n, nfile, finiti, fd, aperto, preso; int64_t totale, arrivati, peso, qui; time_t data, mosso; } I = {.fd = -1};
static volatile int BASTA_PEZZO; static volatile int MAI;
static int64_t numero(const char *corpo, const char *k) { char b[24], *f; if (campo(corpo, k, b, sizeof b) != 1 || !b[0]) return -1; errno = 0; long long x = strtoll(b, &f, 10); return errno || *f || x < 0 ? -1 : x; }
/* --- invio. Queste si chiamano con S preso --- */
static void svuota(void) { if (I.fd >= 0) close(I.fd); if (I.casa[0]) percorri(I.casa, togli, NULL, &MAI, 0, NULL); free(I.v); memset(&I, 0, sizeof I); I.fd = -1; }
static void aspetta(void) { BASTA_PEZZO = 1; for (int i = 0; i < 400 && I.preso; i++) { pthread_mutex_unlock(&S); usleep(50000); pthread_mutex_lock(&S); } }
static int mia(const char *id) { if (!I.id[0] || strcmp(I.id, id)) return 0; if (ricevo_tocca()) return 1; if (!I.preso) svuota(); return 0; }
static const char *file_finito(void) {
  struct stat z; const char *e = NULL; if (I.peso > 1 << 20 && fsync(I.fd)) e = perche(errno); if (!e && (fstat(I.fd, &z) || z.st_size != I.peso)) e = "cambiato";
  (void)!fchmod(I.fd, 0777); if (close(I.fd) && !e) e = perche(errno); I.fd = -1; I.aperto = 0; if (e) { snprintf(I.guasto, sizeof I.guasto, "%s", e); return e; }
  struct timeval t[2] = {{I.data, 0}, {I.data, 0}}; if (I.data > 0) utimes(I.vero, t); I.finiti++; return NULL;
}
static int invia(const char *corpo, const char *via, Testo *o) {
  int64_t tot = numero(corpo, "b"), nf = numero(corpo, "f"), lib, t; char d[4], a[LUNGO]; int doppio = campo(corpo, "doppio", d, sizeof d) == 1; const char *e, *male = NULL;
  if (tot < 0 || nf < 0 || nf > MAX_ZIP) return dice(o, 400, "percorso");
  if ((e = cartella_ok(via))) return dice(o, 409, e);
  if (rimuovi_attiva() || !ricevo_prendi()) return dice(o, 409, "occupato");
  char *nn = malloc(MAX_NOMI); Voce *v = calloc(MAX_INVIO, sizeof *v); int n = 0; if (!nn || !v) e = "memoria"; else if (campo(corpo, "nomi", nn, MAX_NOMI) != 1) e = "troppe";
  for (char *r = nn, *f; !e && *r; r = f) {
    f = r + strcspn(r, "\n"); if (*f) *f++ = 0; if (n >= MAX_INVIO) { e = "troppe"; break; }
    male = r; if (!nome_ok(r) || !torna(r) || !unisci(v[n].a, via, r)) { e = "nome"; break; }
    for (int i = 0; i < n && !e; i++) if (uguale(v[i].da, r)) e = "percorso";
    if (!e && servizio(v[n].a)) e = "protetto";
    if (!e && (c_e(v[n].a) || presa(v, n, v[n].a)) && (!doppio || !doppione(v[n].a, via, r, v, n))) e = "esiste";
    if (!e) snprintf(v[n++].da, LUNGO, "%s", r);
  }
  if (!e && !n) e = "percorso";
  if (!e && percorso(a, sizeof a, via) && spazio_disco(a, &lib, &t) >= 0 && tot + MARGINE(via) > lib) e = "spazio", male = NULL;
  if (!e) { /* da qui l'invio di prima, se c'era, è abbandonato */
    pthread_mutex_lock(&S); if (I.id[0]) { aspetta(); if (!I.preso) svuota(); }
    if (I.preso) e = "occupato"; else if (!(e = appoggio(v[0].a, I.casa, sizeof I.casa, "arrivo")) && a_caso(I.id)) e = "codice"; if (e && !I.preso) svuota();
    if (!e) { I.v = v; v = NULL; I.n = n; I.nfile = (int)nf; I.totale = tot; I.mosso = time(NULL); t_f(o, "{\"id\":\"%s\"}", I.id); }
    pthread_mutex_unlock(&S); male = NULL;
  }
  if (e) { ricevo_lascia(); t_f(o, "{\"errore\":\"%s\"", e); if (male) { t_f(o, ",\"voce\":"); t_js(o, male); } t_f(o, "}"); }
  free(nn); free(v); return e ? 409 : 200;
}
/* apre il prossimo file, o dice da dove riprendere quello aperto. Un nome che finisce con / è una cartella vuota */
static const char *apri(const char *rel, int64_t b, int64_t data) {
  if (I.guasto[0]) return I.guasto;
  if (!strcmp(I.file, rel) && rel[0]) return NULL;
  if (I.aperto) return "cambiato";
  char x[LUNGO], p[LUNGO]; size_t l = strlen(rel); int dir = l && rel[l - 1] == '/', noto = 0, k = 0; if (!l || l > 800 || (!dir && b < 0)) return "percorso"; snprintf(x, sizeof x, "%s", rel); if (dir) x[l - 1] = 0;
  if (!unisci(p, I.v[0].a, x) || snprintf(I.vero, sizeof I.vero, "%s", I.casa) < 1) return "nome";
  if (!dir && (I.finiti >= I.nfile || b > I.totale - I.arrivati)) return "cambiato";
  for (char *r = x, *f = x; f; r = f + 1, k++) {
    f = strchr(r, '/'); if (f) *f = 0;
    if (!nome_ok(r) || !torna(r)) return "nome";
    if (k > 60) return "profondo";
    if (!k) for (int i = 0; i < I.n; i++) noto |= !strcmp(I.v[i].da, r);
    if (!noto) return "percorso";
    if (strlen(I.vero) + strlen(r) + 2 > sizeof I.vero) return "nome";
    strcat(I.vero, "/"); strcat(I.vero, r);
    if (f || dir) { if (mkdir(I.vero, 0777) && errno != EEXIST) return perche(errno); (void)!chmod(I.vero, 0777); }
    if (!f) break;
  }
  if (dir) return NULL;
  int g = open(I.vero, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0666); if (g < 0) return perche(errno);
  I.fd = g; I.aperto = 1; I.peso = b; I.qui = 0; I.data = data; snprintf(I.file, sizeof I.file, "%s", rel); return b ? NULL : file_finito();
}
static const char *consegna(Testo *o) {
  char d[LUNGO], q[LUNGO * 2 + 2]; struct stat w; if (I.guasto[0]) return I.guasto; if (I.aperto || I.finiti != I.nfile || I.arrivati != I.totale) return "cambiato";
  for (int i = 0; i < I.n; i++) { snprintf(q, sizeof q, "%s/%s", I.casa, I.v[i].da); if (!percorso(d, sizeof d, I.v[i].a)) return "nome"; if (!lstat(d, &w)) return "esiste"; if (lstat(q, &w)) return "cambiato"; }
  for (int i = 0; i < I.n; i++) { snprintf(q, sizeof q, "%s/%s", I.casa, I.v[i].da); if (!percorso(d, sizeof d, I.v[i].a)) return "nome"; if (muovi(q, d)) { const char *e = perche(errno); while (i--) if (percorso(d, sizeof d, I.v[i].a)) { snprintf(q, sizeof q, "%s/%s", I.casa, I.v[i].da); (void)!muovi(d, q); } return e; } }
  t_f(o, "{\"fatto\":"); t_js(o, I.v[0].a); t_f(o, ",\"n\":%d}", I.n); return NULL;
}
/* un pezzo di file, preso dalla rete e scritto subito. La memoria usata è sempre la stessa. Un pezzo nuovo scaccia quello rimasto appeso a una connessione morta */
int scambio_pezzo(int s, const char *id, int64_t da, int64_t lungo, const char *primo, size_t np, Testo *o) {
  pthread_mutex_lock(&S); if (I.preso && !strcmp(I.id, id)) aspetta();
  if (!mia(id)) { pthread_mutex_unlock(&S); return dice(o, 410, "scaduta"); }
  if (I.guasto[0]) { int r = dice(o, 409, I.guasto); pthread_mutex_unlock(&S); return r; }
  if (I.preso || !I.aperto || da != I.qui || lungo < 1 || lungo > I.peso - I.qui) { t_f(o, "{\"errore\":\"dove\",\"da\":%lld}", (long long)I.qui); pthread_mutex_unlock(&S); return 409; }
  uint8_t *b = malloc(BUFFER); if (!b) { pthread_mutex_unlock(&S); return dice(o, 500, "memoria"); }
  I.preso = 1; BASTA_PEZZO = 0; int fd = I.fd; pthread_mutex_unlock(&S);
  struct timeval w = {1, 0}; setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &w, sizeof w);
  int64_t letti = 0, scritti = 0; size_t k = 0; int fermo = 0, giu = 0; const char *e = NULL; if ((int64_t)np > lungo) np = (size_t)lungo;
  while (!giu && !e && scritti < lungo) {
    if (letti < lungo && k < BUFFER) {
      if (np) { size_t c = np < BUFFER - k ? np : BUFFER - k; memcpy(b + k, primo, c); primo += c; np -= c; k += c; letti += (int64_t)c; }
      else {
        size_t c = BUFFER - k; if ((int64_t)c > lungo - letti) c = (size_t)(lungo - letti); ssize_t x = recv(s, b + k, c, 0);
        if (x > 0) k += (size_t)x, letti += x, fermo = 0; else if (x < 0 && errno == EINTR) continue; else if (x < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) giu = ++fermo >= FERMO; else giu = 1;
      }
      if (BASTA_PEZZO || chiudo() || !ricevo_tocca()) giu = 1;
      if (k < BUFFER && letti < lungo && !giu) continue;
    }
    for (size_t i = 0; i < k && !e;) { ssize_t x = pwrite(fd, b + i, k - i, (off_t)(da + scritti)); if (x < 0 && errno == EINTR) continue; if (x <= 0) e = perche(x ? errno : ENOSPC); else i += (size_t)x, scritti += x; }
    k = 0;
  }
  free(b); pthread_mutex_lock(&S); I.preso = 0; I.mosso = time(NULL); I.qui += scritti; I.arrivati += scritti; if (e) snprintf(I.guasto, sizeof I.guasto, "%s", e); else if (I.qui == I.peso) e = file_finito();
  int r = 200; if (e) r = dice(o, 409, e); else t_f(o, "{\"da\":%lld}", (long long)I.qui);
  pthread_mutex_unlock(&S); return r;
}
void scambio_pulisci(const char *disco) { /* quello che resta di un invio abbandonato, o di una console spenta a metà */
  char a[LUNGO]; struct stat s; if (pthread_mutex_trylock(&S)) return;
  if (I.id[0]) { if (!I.preso && time(NULL) - I.mosso > 1800) { svuota(); ricevo_lascia(); } }
  else if (appoggio_via(disco, a, sizeof a, "arrivo") && !lstat(a, &s) && S_ISDIR(s.st_mode)) percorri(a, togli, NULL, &MAI, 0, NULL);
  pthread_mutex_unlock(&S);
}
/* --- scarico: un biglietto a caso vale per quelle voci e basta, così il link non porta con sé la chiave --- */
typedef struct { char *nome; int64_t b, t, dove; uint32_t crc; int dir, modo; } Pezzo;
typedef struct { Pezzo *p; int n, posti; size_t base; int64_t b; } Lista;
typedef struct { char id[33], via[LUNGO], *nomi, nome[300]; int zip; time_t t; } Biglietto;
static Biglietto B[8]; static int USCITE; static pthread_mutex_t U = PTHREAD_MUTEX_INITIALIZER, O = PTHREAD_MUTEX_INITIALIZER;
static const char *raccogli(const char *p, const struct stat *s, int dove, void *x) {
  Lista *l = x; if (dove == 2) return NULL; if (!dove && !S_ISREG(s->st_mode)) return "collegamento"; if (chiudo()) return "fermato"; const char *n = p + l->base; if (!torna(n)) return "nome"; if (strlen(n) > 60000 || l->n >= MAX_ZIP) return "troppe";
  if (l->n == l->posti) { int k = l->posti ? l->posti * 2 : 64; Pezzo *q = realloc(l->p, (size_t)k * sizeof *q); if (!q) return "memoria"; l->p = q; l->posti = k; }
  Pezzo *q = l->p + l->n; memset(q, 0, sizeof *q); if (!(q->nome = malloc(strlen(n) + 2))) return "memoria"; sprintf(q->nome, "%s%s", n, dove ? "/" : ""); q->dir = dove; q->b = dove ? 0 : s->st_size; q->t = s->st_mtime; q->modo = (int)(s->st_mode & 0777); l->n++; l->b += q->b; return NULL;
}
static void lista_via(Lista *l) { for (int i = 0; i < l->n; i++) free(l->p[i].nome); free(l->p); memset(l, 0, sizeof *l); }
static const char *elenca_zip(const char *via, const char *nomi, Lista *l) { /* via è la cartella se ci sono i nomi, se no la voce stessa */
  char q[LUNGO], a[LUNGO], su[LUNGO]; const char *e = NULL; snprintf(su, sizeof su, "%s", via); if (!nomi) *strrchr(su, '/') = 0; if (!percorso(a, sizeof a, su)) return "nome"; l->base = strlen(a) + 1;
  for (const char *r = nomi ? nomi : ""; !e;) {
    size_t k = strcspn(r, "\n"); char n[LUNGO]; if (nomi) { if (!k || k >= sizeof n) return "percorso"; snprintf(n, sizeof n, "%.*s", (int)k, r); if (strchr(n, '/') || !unisci(q, via, n)) return "percorso"; } else snprintf(q, sizeof q, "%s", via);
    if (!(e = prendi_ok(q))) e = percorso(a, sizeof a, q) ? percorri(a, raccogli, l, &MAI, 0, NULL) : "nome";
    r += k; if (!*r || !*++r) break;
  }
  return e;
}
/* esce: con s < 0 conta soltanto, così la lunghezza dichiarata è per forza quella vera */
typedef struct { int s, rotto; int64_t n; } Esce;
static int spingi(int s, const char *p, size_t n) { for (int fermo = 0; n;) { ssize_t k = send(s, p, n, MSG_NOSIGNAL); if (chiudo()) return -1; if (k > 0) { p += k; n -= (size_t)k; fermo = 0; } else if (k < 0 && errno == EINTR) continue; else if (k < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) { if (++fermo >= 60) return -1; } else return -1; } return 0; }
static void fuori(Esce *u, const void *p, size_t n) { if (u->rotto) return; if (u->s >= 0 && spingi(u->s, p, n)) u->rotto = 1; else u->n += (int64_t)n; }
static uint8_t *m2(uint8_t *p, uint32_t x) { p[0] = (uint8_t)x; p[1] = (uint8_t)(x >> 8); return p + 2; }
static uint8_t *m4(uint8_t *p, uint32_t x) { return m2(m2(p, x), x >> 16); }
static uint8_t *m8(uint8_t *p, int64_t x) { return m4(m4(p, (uint32_t)x), (uint32_t)((uint64_t)x >> 32)); }
#define G4 0xffffffffLL
static uint32_t quando(int64_t t) { static pthread_mutex_t T = PTHREAD_MUTEX_INITIALIZER; time_t x = (time_t)t; struct tm m = {0}, *p; pthread_mutex_lock(&T); if ((p = localtime(&x))) m = *p; pthread_mutex_unlock(&T); return m.tm_year < 80 || m.tm_year > 207 ? 0x210000 : (uint32_t)(m.tm_year - 80) << 25 | (uint32_t)(m.tm_mon + 1) << 21 | (uint32_t)m.tm_mday << 16 | (uint32_t)m.tm_hour << 11 | (uint32_t)m.tm_min << 5 | (uint32_t)m.tm_sec / 2; }
static void corpo_file(Esce *u, const char *a, int64_t da, int64_t n, int64_t intero, uint32_t *crc) { /* n byte da "da"; se il file non è più lungo "intero" si interrompe, e chi scarica se ne accorge */
  if (u->s < 0) { u->n += n; return; } struct stat s; int f = open(a, O_RDONLY | O_NOFOLLOW); uint8_t *b = f < 0 ? NULL : malloc(BUFFER); if (!b || fstat(f, &s) || !S_ISREG(s.st_mode) || s.st_size != intero) u->rotto = 1;
  while (n && !u->rotto) { ssize_t k = pread(f, b, n < (int64_t)BUFFER ? (size_t)n : BUFFER, (off_t)da); if (k < 0 && errno == EINTR) continue; if (k <= 0) { u->rotto = 1; break; } if (crc) *crc = (uint32_t)crc32(*crc, b, (uInt)k); fuori(u, b, (size_t)k); da += k; n -= k; }
  free(b); if (f >= 0) close(f);
}
static void zip(Lista *l, const char *casa, Esce *u) {
  uint8_t h[80], *p; char a[LUNGO * 2];
  for (int i = 0; i < l->n && !u->rotto; i++) { /* il controllo (CRC) si sa solo alla fine: sta dopo il file, come prevede il formato */
    Pezzo *q = l->p + i; int g = q->b >= G4; size_t m = strlen(q->nome); q->dove = u->n; q->crc = 0;
    p = m4(h, 0x04034b50); p = m2(p, g ? 45 : 20); p = m2(p, q->dir ? 0x800 : 0x808); p = m2(p, 0); p = m4(p, quando(q->t)); p = m4(p, 0); p = m4(p, g ? 0xffffffffu : 0); p = m4(p, g ? 0xffffffffu : 0); p = m2(p, (uint32_t)m); p = m2(p, g ? 20 : 0); fuori(u, h, (size_t)(p - h)); fuori(u, q->nome, m);
    if (g) { p = m2(h, 1); p = m2(p, 16); p = m8(p, 0); p = m8(p, 0); fuori(u, h, 20); }
    if (q->dir) continue;
    if (snprintf(a, sizeof a, "%.*s/%s", (int)l->base - 1, casa, q->nome) >= (int)sizeof a) { u->rotto = 1; break; }
    corpo_file(u, a, 0, q->b, q->b, &q->crc); p = m4(h, 0x08074b50); p = m4(p, q->crc); if (g) p = m8(m8(p, q->b), q->b); else p = m4(m4(p, (uint32_t)q->b), (uint32_t)q->b); fuori(u, h, (size_t)(p - h));
  }
  int64_t da = u->n;
  for (int i = 0; i < l->n && !u->rotto; i++) {
    Pezzo *q = l->p + i; int g = q->b >= G4, z = q->dove >= G4; size_t m = strlen(q->nome); uint32_t x = (g ? 16u : 0) + (z ? 8u : 0);
    p = m4(h, 0x02014b50); p = m2(p, 0x300 | 45); p = m2(p, g || z ? 45 : 20); p = m2(p, q->dir ? 0x800 : 0x808); p = m2(p, 0); p = m4(p, quando(q->t)); p = m4(p, q->crc); p = m4(p, g ? 0xffffffffu : (uint32_t)q->b); p = m4(p, g ? 0xffffffffu : (uint32_t)q->b); p = m2(p, (uint32_t)m); p = m2(p, x ? x + 4 : 0); p = m2(p, 0); p = m2(p, 0); p = m2(p, 0);
    p = m4(p, (uint32_t)(q->dir ? 040000 | q->modo : 0100000 | q->modo) << 16 | (q->dir ? 16 : 0)); p = m4(p, z ? 0xffffffffu : (uint32_t)q->dove); fuori(u, h, 46); fuori(u, q->nome, m);
    if (x) { p = m2(h, 1); p = m2(p, x); if (g) p = m8(m8(p, q->b), q->b); if (z) p = m8(p, q->dove); fuori(u, h, (size_t)(p - h)); }
  }
  int64_t lungo = u->n - da, fine = u->n; int g = l->n >= 0xffff || da >= G4 || lungo >= G4;
  if (g) { p = m4(h, 0x06064b50); p = m8(p, 44); p = m2(p, 0x300 | 45); p = m2(p, 45); p = m4(p, 0); p = m4(p, 0); p = m8(p, l->n); p = m8(p, l->n); p = m8(p, lungo); p = m8(p, da); p = m4(p, 0x07064b50); p = m4(p, 0); p = m8(p, fine); p = m4(p, 1); fuori(u, h, (size_t)(p - h)); }
  p = m4(h, 0x06054b50); p = m4(p, 0); p = m2(p, g ? 0xffff : (uint32_t)l->n); p = m2(p, g ? 0xffff : (uint32_t)l->n); p = m4(p, g ? 0xffffffffu : (uint32_t)lungo); p = m4(p, g ? 0xffffffffu : (uint32_t)da); p = m2(p, 0); fuori(u, h, 22);
}
static int scarica(const char *corpo, const char *via, Testo *o) {
  char *nn = malloc(MAX_NOMI), a[LUNGO], id[33]; struct stat s; const char *e = NULL; Lista l = {0}; int zippo = 1; int64_t b = 0; if (!nn) return dice(o, 500, "memoria");
  int k = campo(corpo, "nomi", nn, MAX_NOMI); if (k < 0) e = "troppe"; else if (!pulita(via)) e = "percorso"; else if (k && !nn[0]) e = "percorso"; if (!k) { free(nn); nn = NULL; }
  if (!e && !nn && !(e = prendi_ok(via))) { if (!percorso(a, sizeof a, via) || lstat(a, &s)) e = "sparito"; else if (S_ISREG(s.st_mode)) zippo = 0, b = s.st_size; }
  if (!e && zippo && !(e = elenca_zip(via, nn, &l))) { Esce u = {-1, 0, 0}; char su[LUNGO]; if (percorso(su, sizeof su, via)) { zip(&l, su, &u); b = u.n; } else e = "nome"; }
  lista_via(&l); if (!e && a_caso(id)) e = "codice"; if (e) { free(nn); return dice(o, 409, e); }
  pthread_mutex_lock(&U); int v = 0; for (int i = 0; i < 8; i++) if (B[i].t < B[v].t) v = i;
  Biglietto *t = B + v; free(t->nomi); memcpy(t->id, id, 33); snprintf(t->via, sizeof t->via, "%s", via); t->nomi = nn; t->zip = zippo; t->t = time(NULL); snprintf(t->nome, sizeof t->nome, "%.250s%s", strrchr(via, '/') + 1, zippo ? ".zip" : "");
  t_f(o, "{\"biglietto\":\"%s\",\"b\":%lld,\"nome\":", id, (long long)b); t_js(o, t->nome); t_f(o, "}"); pthread_mutex_unlock(&U); return 200;
}
static int prendi_biglietto(const char *id, Biglietto *c) { /* una copia; vale un'ora dall'ultimo uso */
  int r = 0; pthread_mutex_lock(&U); for (int i = 0; i < 8 && strlen(id) == 32; i++) if (!strcmp(B[i].id, id) && time(NULL) - B[i].t < 3600) { B[i].t = time(NULL); *c = B[i]; c->nomi = B[i].nomi ? strdup(B[i].nomi) : NULL; r = !B[i].nomi || c->nomi; break; } pthread_mutex_unlock(&U); return r;
}
static int uscite(int d) { pthread_mutex_lock(&O); int n = USCITE += d; pthread_mutex_unlock(&O); return n; }
static const char *manda_file(int s, Biglietto *t, const char *range, const char *se, int solo) { /* NULL = risposto, se no lo stato HTTP da dare */
  char a[LUNGO], h[2600], n1[260], n2[1000], et[48], cr[80] = ""; struct stat z = {0}; Lista l = {0}; int64_t da = 0, n, tot; int parte = 0; const char *e; if (!percorso(a, sizeof a, t->via)) return "404 Not Found";
  if (t->zip) { if ((e = elenca_zip(t->via, t->nomi, &l))) { lista_via(&l); return "409 Changed"; } Esce u = {-1, 0, 0}; zip(&l, a, &u); tot = u.n; et[0] = 0; }
  else { if (prendi_ok(t->via) || lstat(a, &z) || !S_ISREG(z.st_mode)) return "404 Not Found"; tot = z.st_size; snprintf(et, sizeof et, "\"%llx-%llx\"", (unsigned long long)z.st_size, (unsigned long long)z.st_mtime); }
  n = tot;
  if (!t->zip && range && !strncmp(range, "bytes=", 6) && !strchr(range, ',') && (!se || !strcmp(se, et))) {
    const char *r = range + 6; char *f; int64_t x = 0, y = tot - 1; errno = 0; if (*r == '-') { x = strtoll(r + 1, &f, 10); x = x <= 0 ? tot : x > tot ? 0 : tot - x; } else { x = strtoll(r, &f, 10); if (f > r && *f == '-' && f[1]) { int64_t w = strtoll(f + 1, &f, 10); if (w < y) y = w; } }
    if (errno || x < 0 || x >= tot || y < x) { snprintf(h, sizeof h, "HTTP/1.1 416 Range Not Satisfiable\r\nContent-Range: bytes */%lld\r\nContent-Length: 0\r\nConnection: close\r\n\r\n", (long long)tot); spingi(s, h, strlen(h)); return NULL; }
    da = x; n = y - x + 1; parte = 1; snprintf(cr, sizeof cr, "Content-Range: bytes %lld-%lld/%lld\r\n", (long long)x, (long long)y, (long long)tot);
  }
  size_t i = 0, j = 0; for (const unsigned char *c = (const unsigned char *)t->nome; *c; c++) { if (i < sizeof n1 - 1) n1[i++] = *c < 32 || *c > 126 || strchr("\"\\%;", *c) ? '_' : (char)*c; if (j < sizeof n2 - 4) { if ((*c >= '0' && *c <= '9') || (*c >= 'a' && *c <= 'z') || (*c >= 'A' && *c <= 'Z') || strchr("-._~", *c)) n2[j++] = (char)*c; else j += (size_t)snprintf(n2 + j, 4, "%%%02X", *c); } } n1[i] = n2[j] = 0;
  int k = snprintf(h, sizeof h, "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %lld\r\n%sContent-Disposition: attachment; filename=\"%s\"; filename*=UTF-8''%s\r\nAccept-Ranges: %s\r\n%s%s%sConnection: close\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: default-src 'none'; sandbox\r\n\r\n",
    parte ? "206 Partial Content" : "200 OK", t->zip ? "application/zip" : "application/octet-stream", (long long)n, cr, n1, n2, t->zip ? "none" : "bytes", et[0] ? "ETag: " : "", et, et[0] ? "\r\n" : "");
  if (k > 0 && k < (int)sizeof h && !spingi(s, h, (size_t)k) && !solo) { Esce u = {s, 0, 0}; if (t->zip) zip(&l, a, &u); else corpo_file(&u, a, da, n, tot, NULL); }
  lista_via(&l); return NULL;
}
const char *scambio_manda(int s, const char *id, const char *range, const char *se, int solo) {
  Biglietto t = {0}; struct timeval w = {1, 0}; if (!prendi_biglietto(id, &t)) { free(t.nomi); return "404 Not Found"; } if (uscite(1) > 4) { uscite(-1); free(t.nomi); return "503 Service Unavailable"; }
  setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &w, sizeof w); const char *e = manda_file(s, &t, range, se, solo); uscite(-1); free(t.nomi); if (prendi_biglietto(id, &t)) free(t.nomi); return e;
}
int scambio_servi(const char *verbo, const char *corpo, const char *via, Testo *o) {
  if (!strcmp(verbo, "scarica")) return scarica(corpo, via, o);
  if (!strcmp(verbo, "invia")) return invia(corpo, via, o);
  int ap = !strcmp(verbo, "apri"), co = !strcmp(verbo, "consegna"), an = !strcmp(verbo, "annulla"); if (!ap && !co && !an) return 0;
  char id[40], rel[LUNGO]; if (campo(corpo, "id", id, sizeof id) != 1 || (ap && campo(corpo, "file", rel, sizeof rel) != 1)) return dice(o, 400, "percorso");
  pthread_mutex_lock(&S); if (I.preso && !strcmp(I.id, id)) aspetta(); if (!mia(id)) { pthread_mutex_unlock(&S); return dice(o, 410, "scaduta"); } if (I.preso) { pthread_mutex_unlock(&S); return dice(o, 409, "occupato"); }
  const char *e = NULL; int fine = an; I.mosso = time(NULL);
  if (ap) { if (!(e = apri(rel, numero(corpo, "b"), numero(corpo, "t")))) t_f(o, "{\"da\":%lld}", (long long)(rel[strlen(rel) - 1] == '/' ? 0 : I.qui)); }
  else if (co) { e = consegna(o); fine = !e; } else t_f(o, "{}");
  char g[24]; if (e) { snprintf(g, sizeof g, "%s", e); free(o->s); memset(o, 0, sizeof *o); }
  if (fine) { svuota(); ricevo_lascia(); } pthread_mutex_unlock(&S); if (co && !e) { dimentica(); rileggi(); } return e ? dice(o, 409, g) : 200;
}
void scambio_chiudi(void) { /* chiudendo, un invio a metà si butta e gli scarichi si interrompono */
  pthread_mutex_lock(&S); if (I.preso) aspetta(); if (I.id[0] && !I.preso) svuota(); pthread_mutex_unlock(&S); for (int i = 0; i < 200 && uscite(0); i++) usleep(50000);
  pthread_mutex_lock(&U); for (int i = 0; i < 8; i++) free(B[i].nomi); memset(B, 0, sizeof B); pthread_mutex_unlock(&U);
}
