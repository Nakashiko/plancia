#include "lettore.h"
#include "sqlite_min.h"
#include <arpa/inet.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>
#ifdef PC
#include <sys/vfs.h>
int64_t FINTO_LIBERO, FINTO_TOTALE; uint32_t FINTO_FW;
#else
#include <sys/param.h>
#include <sys/mount.h>
#include <ps5/kernel.h>
#endif
char RADICE[512];
static int via(char *o, size_t m, const char *p) { int n = snprintf(o, m, "%s%s", RADICE, p); return n > 0 && (size_t)n < m; }
int percorso(char *o, size_t m, const char *p) { return via(o, m, p); }
uint8_t *leggi_file(const char *p, size_t max, size_t *n) {
  char v[1024]; struct stat s; *n = 0; if (!via(v, sizeof v, p)) return NULL;
  int f = open(v, O_RDONLY | O_NONBLOCK); if (f < 0) return NULL;
  uint8_t *b = NULL;
  if (!fstat(f, &s) && S_ISREG(s.st_mode) && s.st_size > 0 && (uint64_t)s.st_size <= max && (b = malloc((size_t)s.st_size + 1))) {
    while (*n < (size_t)s.st_size) { ssize_t k = read(f, b + *n, (size_t)s.st_size - *n); if (k < 0 && errno == EINTR) continue; if (k <= 0) break; *n += (size_t)k; }
    b[*n] = 0; if (*n != (size_t)s.st_size) { free(b); b = NULL; *n = 0; }
  }
  close(f); return b;
}
static int esiste(const char *p, struct stat *s) { char v[1024]; return via(v, sizeof v, p) && !stat(v, s); }
static int codice(const char *s) { for (int i = 0; i < 9; i++) if (i < 4 ? s[i] < 'A' || s[i] > 'Z' : s[i] < '0' || s[i] > '9') return 0; return !s[9]; }
static Titolo *trova(Console *c, const char *id) { for (int i = 0; i < c->n; i++) if (!strcmp(c->t[i].id, id)) return &c->t[i]; return NULL; }
/* "01.003.001" -> "1.3.1", "01.905.000" -> "1.905": come la mostra la PS5 */
void versione(const char *s, char *o, size_t m) {
  unsigned a, b, c; char f[8] = ""; o[0] = 0;
  if (sscanf(s, "%u.%7[0-9].%u", &a, f, &c) == 3 && strlen(f) == 3) { b = (unsigned)atoi(f); if (c) snprintf(o, m, "%u.%u.%u", a, b, c); else if (b < 100) snprintf(o, m, "%u.%02u", a, b); else snprintf(o, m, "%u.%u", a, b); }
  else if (sscanf(s, "%u.%7[0-9]", &a, f) == 2) snprintf(o, m, "%u.%s", a, f);
}
static int collegamento(const char *id, const char *nome, char *o, size_t m) {
  char p[128]; size_t n; snprintf(p, sizeof p, "/user/app/%s/%s", id, nome); char *b = (char *)leggi_file(p, 4096, &n); if (!b) return 0;
  while (n && strchr("\r\n \t", b[n - 1])) b[--n] = 0;
  int ok = b[0] == '/' && n < m && n == strlen(b) && !strstr(b, ".."); if (ok) memcpy(o, b, n + 1);
  free(b); return ok;
}
/* il nome nella prima lingua disponibile dell'elenco */
static int nome_json(const char *j, size_t n, const char *const *L, char *o, size_t m) {
  for (; *L; L++) if (**L && json_prendi(j, n, (const char *const[]){"localizedParameters", *L, "titleName", NULL}, o, m) && *o) return 1;
  return 0;
}
static void scheda(Titolo *t) {
  static const char *const LUOGHI[] = {"/user/appmeta/%s/", "/system_data/priv/appmeta/%s/", "/user/app/%s/sce_sys/", "/user/app/%s/"};
  char p[320], b[1024], lingua[24]; size_t n; struct stat s; int fatto = 0; snprintf(t->nome, sizeof t->nome, "%s", t->id);
  for (int i = 0; i < 4; i++) {
    char base[200]; snprintf(base, sizeof base, LUOGHI[i], t->id);
    if (!fatto) {
      snprintf(p, sizeof p, "%sparam.json", base); char *j = (char *)leggi_file(p, 1 << 20, &n);
      if (j) {
        json_prendi(j, n, (const char *const[]){"localizedParameters", "defaultLanguage", NULL}, lingua, sizeof lingua);
        fatto = nome_json(j, n, (const char *const[]){"it-IT", "en-GB", "en-US", lingua, NULL}, t->nome, sizeof t->nome);
        if (fatto) nome_json(j, n, (const char *const[]){"en-US", "en-GB", lingua, NULL}, t->en, sizeof t->en);
        if (json_prendi(j, n, (const char *const[]){"contentVersion", NULL}, b, sizeof b)) versione(b, t->ver, sizeof t->ver);
        /* il giorno in cui è stata preparata questa versione: "2026-09-17 03:02:36" */
        if (json_prendi(j, n, (const char *const[]){"pubtools", "creationDate", NULL}, b, sizeof b) && strlen(b) >= 10) { int bene = 1; for (int k = 0; k < 10; k++) bene &= k == 4 || k == 7 ? b[k] == '-' : b[k] >= '0' && b[k] <= '9'; if (bene) { memcpy(t->creata, b, 10); t->creata[10] = 0; } }
        if (json_prendi(j, n, (const char *const[]){"versionFileUri", NULL}, b, sizeof b)) { size_t z = strcspn(b, " \t\r\n"); b[z] = 0; if (z < sizeof t->uri && !strncmp(b, "https://", 8)) strcpy(t->uri, b); }
        if (!fatto) snprintf(t->nome, sizeof t->nome, "%s", t->id);
        fatto = fatto || t->ver[0]; free(j);
      } else {
        snprintf(p, sizeof p, "%sparam.sfo", base); uint8_t *f = leggi_file(p, 1 << 20, &n);
        if (f) { fatto = sfo_prendi(f, n, "TITLE_05", t->nome, sizeof t->nome) || sfo_prendi(f, n, "TITLE", t->nome, sizeof t->nome); if (!fatto) snprintf(t->nome, sizeof t->nome, "%s", t->id); else if (!sfo_prendi(f, n, "TITLE_01", t->en, sizeof t->en)) sfo_prendi(f, n, "TITLE", t->en, sizeof t->en); if (sfo_prendi(f, n, "APP_VER", b, sizeof b)) versione(b, t->ver, sizeof t->ver); free(f); }
      }
    }
    if (!t->icona) { snprintf(p, sizeof p, "%sicon0.png", base); if (esiste(p, &s) && S_ISREG(s.st_mode)) { t->icona = 1; snprintf(t->pezzi[1], sizeof t->pezzi[1], "%s", base); } }
    if (t->icona && !t->sfondo) { snprintf(p, sizeof p, "%spic0.png", t->pezzi[1]); t->sfondo = esiste(p, &s) && S_ISREG(s.st_mode); }
  }
}
static void elenca(Console *c, const char *base, int esterno) {
  char v[1024]; if (!via(v, sizeof v, base)) return;
  DIR *d = opendir(v); if (!d) return;
  for (struct dirent *e; (e = readdir(d)) && c->n < MAX_TITOLI;) {
    if (!codice(e->d_name) || !strncmp(e->d_name, "NPXS", 4)) continue;             /* NPXS: programmi della Sony */
    Titolo *t = trova(c, e->d_name); if (t) { t->suEsterno |= esterno; continue; }
    t = &c->t[c->n++]; memset(t, 0, sizeof *t); memcpy(t->id, e->d_name, 10); t->suEsterno = esterno; t->secondi = -1;
  }
  closedir(d);
}
/* --- app.db: ore e ultima partita, sommando i profili. Non legge nomi o codici degli account. --- */
typedef struct { int64_t concetto, secondi; char id[10], ultima[11]; } Uso;
typedef struct { Uso *u; int n, max, icone; char tab[64][64]; int nt; Console *c; int base; } Usi;
static void giorno(const SqVal *v, char *o) { if (v->tipo != SQ_TESTO || v->n < 10) return; for (int i = 0; i < 10; i++) if (i == 4 || i == 7 ? v->s[i] != '-' : v->s[i] < '0' || v->s[i] > '9') return; if (memcmp(v->s, o, 10) > 0) { memcpy(o, v->s, 10); o[10] = 0; } }
static void tabelle(void *x, const char *n) { Usi *u = x; if (u->nt < 64 && strlen(n) < 64 && (!strncmp(n, "tbl_concepticoninfo_", 20) || !strncmp(n, "tbl_iconinfo_", 13))) strcpy(u->tab[u->nt++], n); }
static int uso(void *x, const SqColonne *c, int n, const SqVal *v) {
  Usi *u = x; const SqVal *id = sq_col(c, n, v, u->icone ? "titleId" : "primaryTitleId"), *k = sq_col(c, n, v, "localConceptId"), *s = sq_col(c, n, v, "totalPlayedTime");
  if (u->n == u->max) { int m = u->max ? u->max * 2 : 512; Uso *p = m > 65536 ? NULL : realloc(u->u, (size_t)m * sizeof *p); if (!p) return 1; u->u = p; u->max = m; }
  Uso *r = &u->u[u->n++]; memset(r, 0, sizeof *r); r->concetto = k->tipo == SQ_INTERO ? k->i : 0; r->secondi = s->tipo == SQ_INTERO && s->i >= 0 && s->i < 4000000000LL ? s->i : -1;
  if (id->tipo == SQ_TESTO && id->n == 9) memcpy(r->id, id->s, 9);
  giorno(sq_col(c, n, v, "lastPlayedDate"), r->ultima); return 0;
}
static int partite(Console *c) {
  static const char *const P = "/system_data/priv/mms/app.db"; char w[64]; snprintf(w, sizeof w, "%s-wal", P);
  for (int giro = 0; giro < 4; giro++) {
    struct stat a, b; if (!esiste(P, &a)) return 0;
    size_t n, m; uint8_t *d = leggi_file(P, 64 << 20, &n), *l = leggi_file(w, 64 << 20, &m); Sq q; Usi u = {0}; int ok = 0;
    if (d && esiste(P, &b) && a.st_mtime == b.st_mtime && a.st_size == b.st_size && !sq_apri(&q, d, n, l, m)) {
      ok = !sq_elenco(&q, tabelle, &u) && u.nt;
      for (int i = 0; ok && i < u.nt; i++) { /* per ogni profilo: il gioco -> il suo concetto -> ore e data */
        if (strncmp(u.tab[i], "tbl_iconinfo_", 13)) continue;
        char t[80]; snprintf(t, sizeof t, "tbl_concepticoninfo_%s", u.tab[i] + 13); u.n = 0; u.icone = 0; ok = !sq_tabella(&q, t, uso, &u); int nc = u.n; u.icone = 1; ok = ok && !sq_tabella(&q, u.tab[i], uso, &u);
        for (int j = nc; ok && j < u.n; j++) {
          Uso *r = &u.u[j]; Titolo *g = trova(c, r->id); if (!g) continue;
          if (memcmp(r->ultima, g->ultima, 10) > 0) memcpy(g->ultima, r->ultima, 11);
          for (int z = 0; z < nc; z++) if ((r->concetto && u.u[z].concetto == r->concetto) || !strcmp(u.u[z].id, r->id)) { if (u.u[z].secondi >= 0) g->secondi = (g->secondi < 0 ? 0 : g->secondi) + u.u[z].secondi; if (memcmp(u.u[z].ultima, g->ultima, 10) > 0) memcpy(g->ultima, u.u[z].ultima, 11); break; }
        }
      }
      sq_chiudi(&q);
      if (!ok) for (int i = 0; i < c->n; i++) c->t[i].secondi = -1, c->t[i].ultima[0] = 0;
    }
    free(u.u); free(d); free(l); if (ok) return 1;
    usleep(400000);
  }
  return 0;
}
static int porta(int p) { /* un programma ascolta sulla console? si collega e chiude subito */
  int s = socket(AF_INET, SOCK_STREAM, 0), r = 0; if (s < 0) return 0;
  struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_port = htons((uint16_t)p); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); fcntl(s, F_SETFL, O_NONBLOCK);
  if (!connect(s, (struct sockaddr *)&a, sizeof a)) r = 1;
  else if (errno == EINPROGRESS) { struct pollfd f = {s, POLLOUT, 0}; int e = 1; socklen_t l = sizeof e; if (poll(&f, 1, 400) == 1 && !getsockopt(s, SOL_SOCKET, SO_ERROR, &e, &l)) r = !e; }
  close(s); return r;
}
void leggi_porte(Console *c) { c->servizi[0] = porta(2120) || porta(2121) || porta(1337); c->servizi[1] = porta(9021); c->servizi[2] = porta(SM_PORTA); }
static const char *const INSTALLATI[] = {"/user/app", "/mnt/ext0/user/app", "/mnt/ext1/user/app"};
int titolo_presente(const char *id) { char p[96]; struct stat s; for (int i = 0; i < 3; i++) { snprintf(p, sizeof p, "%s/%s", INSTALLATI[i], id); if (esiste(p, &s)) return 1; } return 0; }
int origini(Origine *o, int max) {
  char v[1024]; if (!via(v, sizeof v, "/user/app")) return -1;
  DIR *d = opendir(v); if (!d) return -1; int n = 0;
  for (struct dirent *e; (e = readdir(d));) if (codice(e->d_name)) for (int k = 0; k < 2; k++) {
    char b[512]; if (!collegamento(e->d_name, k ? "mount_img.lnk" : "mount.lnk", b, sizeof b)) continue;
    if (n == max) { closedir(d); return -1; }
    size_t l = strlen(b); while (l > 1 && b[l - 1] == '/') b[--l] = 0;
    memcpy(o[n].id, e->d_name, 10); snprintf(o[n++].via, sizeof o->via, "%s", !strncmp(b, "/user/data/", 11) ? b + 5 : b); /* /data e /user/data sono la stessa cartella */
  }
  closedir(d); return n;
}
/* La PS5 toglie anche la scheda di un'app rimossa: il nome lo annota Plancia quando la rimuove lei, una riga per volta. */
#define RIMOSSE "/data/plancia/rimosse"
void ricorda_rimossa(const char *id, const char *nome) {
  char v[1024], r[260]; struct stat s; int n = snprintf(r, sizeof r, "%.9s\t%.200s\n", id, nome); if (n < 12 || n >= (int)sizeof r) return;
  for (char *p = r + 10; *p && p < r + n - 1; p++) if ((unsigned char)*p < 32) *p = ' ';
  if (!via(v, sizeof v, "/data/plancia")) return;
  mkdir(v, 0777); if (lstat(v, &s) || !S_ISDIR(s.st_mode) || !via(v, sizeof v, RIMOSSE)) return;
  int f = open(v, O_WRONLY | O_CREAT | O_APPEND | O_NOFOLLOW, 0666); if (f < 0) return;
  if (!fstat(f, &s) && S_ISREG(s.st_mode) && s.st_size < 60000 && write(f, r, (size_t)n) != n) { /* pazienza: manca solo un indizio */ }
  close(f);
}
void titoli_passati(void (*f)(void *x, const char *id, const char *nome), void *x) {
  char v[1024]; DIR *d = via(v, sizeof v, "/user/appmeta") ? opendir(v) : NULL; Titolo *t = malloc(sizeof *t);
  for (struct dirent *e; d && t && (e = readdir(d));) if (codice(e->d_name) && strncmp(e->d_name, "NPXS", 4) && !titolo_presente(e->d_name)) {
    memset(t, 0, sizeof *t); memcpy(t->id, e->d_name, 10); scheda(t); if (strcmp(t->nome, t->id)) f(x, t->id, t->nome);
    if (t->en[0] && strcmp(t->en, t->nome)) f(x, t->id, t->en);
  }
  free(t); if (d) closedir(d);
  size_t n; char *b = (char *)leggi_file(RIMOSSE, 1 << 16, &n), *q = b; if (!b) return;
  for (char *z; q < b + n && (z = memchr(q, '\n', (size_t)(b + n - q))); q = z + 1) { *z = 0; if (z - q > 10 && q[9] == '\t') { q[9] = 0; if (codice(q) && !titolo_presente(q)) f(x, q, q + 10); } }
  free(b);
}
int spazio_fisico(const char *v, int64_t *l, int64_t *t) {
  struct statfs s; if (statfs(v, &s)) return -1;
  *l = (int64_t)s.f_bavail * (int64_t)s.f_bsize; *t = (int64_t)s.f_blocks * (int64_t)s.f_bsize; return 0;
}
/* Sul disco interno la PS5 tiene per sé una parte che il disco conta come libera: 4,5 GB su una console, 85 su un'altra. Vale il numero delle Impostazioni.
   /data è la stessa partizione di /user vista da un'altra parte: si riconosce dal totale. */
int spazio_disco(const char *v, int64_t *l, int64_t *t) {
  char u[1024]; int64_t lu, tu, lp, tp; if (spazio_fisico(v, l, t)) return -1;
  int interno = via(u, sizeof u, "/user") && !spazio_fisico(u, &lu, &tu) && tu == *t;
#ifdef PC
  if (FINTO_TOTALE) *l = FINTO_LIBERO, *t = FINTO_TOTALE;
#endif
  if (!interno || spazio_ps5(&lp, &tp) || lp < 0 || tp <= 0 || lp > tp) return 0;
  *l = lp; *t = tp; return 1;
}
int64_t libero_ora(void) {
  char v[1024]; int64_t l, t; return via(v, sizeof v, "/user") && !spazio_fisico(v, &l, &t) ? l : 0;
}
void leggi_console(Console *c) {
  memset(c, 0, sizeof *c); c->t = calloc(MAX_TITOLI, sizeof *c->t); if (!c->t) return;
  char v[1024]; if (via(v, sizeof v, "/user")) c->conto = spazio_disco(v, &c->libero, &c->totale) == 1;
#ifdef PC
  c->fwn = FINTO_FW;
#else
  c->fwn = kernel_get_fw_version();
#endif
  if (c->fwn) snprintf(c->fw, sizeof c->fw, "%x.%02x", c->fwn >> 24, c->fwn >> 16 & 0xff);
  elenca(c, "/user/app", 0); elenca(c, "/mnt/ext0/user/app", 1); elenca(c, "/mnt/ext1/user/app", 1);
  for (int i = 0; i < c->n; i++) {
    Titolo *t = &c->t[i]; char x[256]; scheda(t);
    t->hb = collegamento(t->id, "mount_img.lnk", x, sizeof x) || collegamento(t->id, "mount.lnk", x, sizeof x);
    /* come è installato: c cartella o immagine montata, p pacchetto; il resto sono icone e programmi di servizio, che non si rimuovono da qui */
    t->modo = t->hb ? 'c' : 0; for (int k = 0; k < 3 && !t->modo; k++) { char q[96]; struct stat z; snprintf(q, sizeof q, "%s/%s/app.pkg", INSTALLATI[k], t->id); if (esiste(q, &z)) t->modo = 'p'; }
    if (t->hb) { strcpy(t->pezzi[0], x); char q[1100], w[64]; size_t m; snprintf(q, sizeof q, "%s/sce_sys/param.json", x); char *j = (char *)leggi_file(q, 1 << 20, &m); if (j && json_prendi(j, m, (const char *const[]){"contentVersion", NULL}, w, sizeof w) && w[0]) versione(w, t->ver, sizeof t->ver); free(j); /* la scheda che tiene la PS5 resta quella del primo giorno: vale quella dentro la cartella */ if (!strncmp(x, "/mnt/usb", 8) || !strncmp(x, "/mnt/ext", 8)) t->suEsterno = 1; }
  }
  c->db = partite(c); leggi_porte(c); c->riquadro = riquadro_presente(); c->letti = (int64_t)time(NULL);
}
/* somma dei file, senza seguire collegamenti né uscire dal disco; una pausa ogni tanto per non affaticare la console */
static void pesa(const char *p, dev_t disco, int fondo, int64_t *tot, int *parz, int *quanti, volatile int *basta) {
  struct stat s; if (lstat(p, &s)) { *parz = 1; return; }
  if (S_ISREG(s.st_mode)) { *tot += s.st_size; return; }
  if (!S_ISDIR(s.st_mode)) return;
  if (fondo && s.st_dev != disco) return;
  DIR *d = fondo > 32 || *basta ? NULL : opendir(p); if (!d) { *parz = 1; return; }
  for (struct dirent *e; (e = readdir(d));) {
    char v[1200]; if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
    if (*basta || snprintf(v, sizeof v, "%s/%s", p, e->d_name) >= (int)sizeof v) { *parz = 1; continue; }
    if (++*quanti % 64 == 0) usleep(2000);
    pesa(v, s.st_dev, fondo + 1, tot, parz, quanti, basta);
  }
  closedir(d);
}
/* --- programmi di Payload Manager --- */
static int cifra(int x) { return x >= '0' && x <= '9'; }
static int lettera(int x) { return (x >= 'a' && x <= 'z') || (x >= 'A' && x <= 'Z'); }
/* versione che comincia in s: cifre, almeno un punto, poi eventuali lettere (1.17beta13b). Torna la lunghezza, 0 se non lo è */
static int numero(const char *s, int n) {
  int i = 0, punti = 0; if (!n || !cifra(s[0])) return 0;
  while (i < n && i < 38 && (cifra(s[i]) || (s[i] == '.' && i + 1 < n && cifra(s[i + 1])))) punti += s[i++] == '.';
  if (!punti) return 0;
  while (i < n && i < 38 && (cifra(s[i]) || lettera(s[i]))) i++;
  return i;
}
static void copia(char *o, size_t m, const char *s, int n) { if (n < 0) n = 0; if ((size_t)n >= m) n = (int)m - 1; memcpy(o, s, (size_t)n); o[n] = 0; }
/* due modi in cui un programma dichiara la sua versione: "nome-version:1.2.3" e "titleName": "Nome v1.2.3" (la scheda dell'app che installa) */
/* il codice dell'app sta nella stessa scheda, poco prima o poco dopo il nome */
static int codice_app(const char *b, int n, char *o) {
  static const char I[] = "\"titleId\""; int k = 0; if (n < 9 || memcmp(b, I, 9)) return 0;
  for (k = 9; k < n && k < 20 && (b[k] == ' ' || b[k] == ':'); k++);
  if (k + 11 > n || b[k] != '"' || b[k + 10] != '"') return 0;
  copia(o, 10, b + k + 1, 9); if (codice(o)) return 1; o[0] = 0; return 0;
}
/* se tocca la fine del blocco letto potrebbe essere tagliata: la si riprende col blocco dopo */
static int dichiarata(const char *b, int n, int fine, Programma *p) {
  static const char A[] = "-version:", T[] = "\"titleName\"";
  for (int i = 0; i < n; i++) {
    if (b[i] == '-' && n - i > 9 && !memcmp(b + i, A, 9)) {
      int k = i, l = numero(b + i + 9, n - i - 9); while (k > 0 && i - k < 60 && (lettera(b[k - 1]) || cifra(b[k - 1]) || b[k - 1] == '-' || b[k - 1] == '_')) k--;
      if (l && i - k >= 2 && (fine || i + 9 + l < n)) { copia(p->segno, sizeof p->segno, b + k, i - k); copia(p->ver, sizeof p->ver, b + i + 9, l); return 1; }
    } else if (b[i] == '"' && n - i > 11 && !memcmp(b + i, T, 11)) {
      if (!fine && n - i < 600) return 0;
      int k = i + 11; while (k < n && (b[k] == ' ' || b[k] == ':')) k++;
      if (k >= n || b[k++] != '"') continue;
      for (int j = k; j < n && j - k < 120 && b[j] != '"' && (unsigned char)b[j] >= 32; j++) {
        int v = b[j] == 'v' || b[j] == 'V', l; if (j == k || b[j - 1] != ' ' || !(l = numero(b + j + v, n - j - v)) || (!fine && j + v + l >= n)) continue;
        copia(p->segno, sizeof p->segno, b + k, j - k - 1); copia(p->ver, sizeof p->ver, b + j + v, l); p->app[0] = 0;
        for (int q = i; q >= 0 && i - q < 400 && !p->app[0]; q--) codice_app(b + q, n - q, p->app);
        for (int q = i; q < n && q - i < 400 && !p->app[0]; q++) codice_app(b + q, n - q, p->app);
        return 1;
      }
    }
  }
  return 0;
}
/* i file grandi si rileggono solo se cambiano */
static struct { char file[160], segno[64], ver[40], app[10]; int64_t peso, data; int trovata; } VISTI[MAX_PROG]; static int NVISTI;
static int nel_file(const char *p, Programma *g) {
  enum { PEZZO = 1 << 16, CODA = 1024 }; struct stat s; if (stat(p, &s) || !S_ISREG(s.st_mode)) return 0;
  int k = 0; while (k < NVISTI && strcmp(VISTI[k].file, g->file)) k++;
  if (k < NVISTI && VISTI[k].peso == s.st_size && VISTI[k].data == (int64_t)s.st_mtime) { if (VISTI[k].trovata) { strcpy(g->segno, VISTI[k].segno); strcpy(g->ver, VISTI[k].ver); strcpy(g->app, VISTI[k].app); } return VISTI[k].trovata; }
  int f = open(p, O_RDONLY), r = 0, giri = 0; if (f < 0) return 0;
  char *b = malloc(PEZZO + CODA); int c = 0; ssize_t l;
  while (b && !r && giri < 1024 && (l = read(f, b + c, PEZZO)) > 0) {
    int n = c + (int)l; r = dichiarata(b, n, 0, g); c = n < CODA ? n : CODA; memmove(b, b + n - c, (size_t)c); if (++giri % 16 == 0) usleep(2000);
  }
  if (b && !r) r = dichiarata(b, c, 1, g);
  free(b); close(f);
  if (k == NVISTI && NVISTI < MAX_PROG) NVISTI++;
  if (k < NVISTI) { strcpy(VISTI[k].file, g->file); VISTI[k].peso = s.st_size; VISTI[k].data = (int64_t)s.st_mtime; VISTI[k].trovata = r; strcpy(VISTI[k].segno, r ? g->segno : ""); strcpy(VISTI[k].ver, r ? g->ver : ""); strcpy(VISTI[k].app, r ? g->app : ""); }
  return r;
}
static int programma(const char *n) { const char *e = strrchr(n, '.'); return e && e != n && (!strcasecmp(e, ".elf") || !strcasecmp(e, ".bin") || !strcasecmp(e, ".js") || !strcasecmp(e, ".lua") || !strcasecmp(e, ".jar")); }
static void aggiungi(Console *c, const char *cart, const char *file, char da) {
  if (c->np >= MAX_PROG || strlen(file) >= sizeof c->p->file) return;
  Programma *g = &c->p[c->np]; memset(g, 0, sizeof *g); g->da = da; strcpy(g->file, file); { char q[700], w[1300]; struct stat z; if (snprintf(q, sizeof q, "%s/%s", cart, file) < (int)sizeof q && via(w, sizeof w, q) && !stat(w, &z)) g->data = (int64_t)z.st_mtime; } { const char *x = strrchr(cart, '/'); snprintf(g->posto, sizeof g->posto, "%.99s", x ? x + 1 : cart); } char p[700], v[1300]; size_t n = 0;
  int tronco = (int)(strrchr(file, '.') - file); copia(g->nome, sizeof g->nome, file, tronco);
  for (int i = 1; i < tronco; i++) if (strchr("-_ ", file[i - 1])) { int x = file[i] == 'v' || file[i] == 'V', l = numero(file + i + x, tronco - i - x); if (l) { copia(g->nome, sizeof g->nome, file, i - 1); copia(g->ver, sizeof g->ver, file + i + x, l); g->letta = 'n'; break; } }
  if (da == 'r') {
    snprintf(p, sizeof p, "%s/meta.json", cart); char *j = (char *)leggi_file(p, 65536, &n), x[100];
    if (j) {
      if (json_prendi(j, n, (const char *const[]){"id", NULL}, x, sizeof x)) copia(g->id, sizeof g->id, x, (int)strlen(x));
      if (json_prendi(j, n, (const char *const[]){"name", NULL}, x, sizeof x) && x[0]) strcpy(g->nome, x);
      if (json_prendi(j, n, (const char *const[]){"version", NULL}, x, sizeof x) && x[0]) { copia(g->ver, sizeof g->ver, x, (int)strlen(x)); g->letta = 'c'; }
      free(j);
    }
  } else if (da == 'm') strcpy(g->id, "pldmgr");
  else if (snprintf(p, sizeof p, "%s/%s", cart, file) < (int)sizeof p && via(v, sizeof v, p)) { Programma d = *g; if (nel_file(v, &d)) { *g = d; g->letta = 'f'; } }
  c->np++;
}
static void primo(Console *c, const char *cart, char da) { /* un programma per cartella; se per caso sono di più, li elenco tutti */
  char v[1024]; DIR *d = via(v, sizeof v, cart) ? opendir(v) : NULL; if (!d) return;
  for (struct dirent *e; (e = readdir(d));) if (e->d_name[0] != '.' && programma(e->d_name)) aggiungi(c, cart, e->d_name, da);
  closedir(d);
}
void leggi_programmi(Console *c) {
  static const char B[] = "/data/pldmgr/payloads"; char p[600], v[1024]; if (!(c->p = calloc(MAX_PROG, sizeof *c->p))) return;
  for (int k = 0; k < 2; k++) {
    snprintf(p, sizeof p, "%s/%s", B, k ? "local" : "repo"); DIR *d = via(v, sizeof v, p) ? opendir(v) : NULL; if (!d) continue;
    for (struct dirent *e; (e = readdir(d));) if (e->d_name[0] != '.' && snprintf(p, sizeof p, "%s/%s/%s", B, k ? "local" : "repo", e->d_name) < (int)sizeof p) primo(c, p, k ? 'l' : 'r');
    closedir(d);
  }
  snprintf(p, sizeof p, "%s/pldmgr", B); primo(c, p, 'm');
}
void misura_titolo(Console *c, int i, volatile int *basta) {
  static const char *const DOVE[] = {"/user/app/%s", "/user/patch/%s", "/user/addcont/%s", "/mnt/ext%d/user/app/%s", "/mnt/ext%d/user/patch/%s", "/mnt/ext%d/user/addcont/%s"};
  Titolo *t = &c->t[i]; char p[256], v[1024]; struct stat s; int64_t in = 0, es = 0, ris = 0, b[2][3] = {{0}}; int parz = 0, q = 0;
  for (int k = 0; k < 9; k++) {
    if (k < 3) snprintf(p, sizeof p, DOVE[k], t->id); else snprintf(p, sizeof p, DOVE[3 + (k - 3) % 3], (k - 3) / 3, t->id);
    if (via(v, sizeof v, p) && !stat(v, &s)) pesa(v, 0, 0, &b[k > 2][k % 3], &parz, &q, basta);
  }
  for (int k = 0; k < 2; k++) { *(k ? &es : &in) = b[k][0] + b[k][1] + b[k][2]; t->agg[k] = b[k][1]; t->dlc[k] = b[k][2]; }
  if (t->hb) {
    int doppio = 0; for (int k = 0; k < i; k++) doppio |= c->t[k].hb && !strcmp(c->t[k].pezzi[0], t->pezzi[0]);
    if (!doppio) { if (via(v, sizeof v, t->pezzi[0])) pesa(v, 0, 0, t->suEsterno ? &es : &in, &parz, &q, basta); else parz = 1; }
  }
  snprintf(p, sizeof p, "/user/download/%s", t->id); if (via(v, sizeof v, p) && !stat(v, &s)) pesa(v, 0, 0, &ris, &parz, &q, basta);
  in += ris; t->ris = ris; t->interni = in; t->esterni = es; t->parziale = parz; t->misurato = 1;
}
int64_t NATO;
void console_json(const Console *c, Testo *t) {
  t_f(t, "{\"modulo\":\"" VERSIONE "\",\"nato\":%lld,\"fw\":\"%s\",\"fwn\":%u,\"libero\":%lld,\"totale\":%lld,\"conto\":%d,\"letti\":%lld,\"db\":%s,\"misura\":%s,\"ftp\":%s,\"elf\":%s,\"riquadro\":%s,\"sm\":%s,\"titoli\":[", (long long)NATO, c->fw, c->fwn, (long long)c->libero, (long long)c->totale, c->conto, (long long)c->letti, c->db ? "true" : "false", c->misura ? "true" : "false", c->servizi[0] ? "true" : "false", c->servizi[1] ? "true" : "false", c->riquadro ? "true" : "false", c->servizi[2] ? "true" : "false");
  for (int i = 0; i < c->n; i++) {
    const Titolo *g = &c->t[i]; t_f(t, "%s{\"id\":\"%s\",\"nome\":", i ? "," : "", g->id); t_js(t, g->nome); if (g->en[0] && strcmp(g->en, g->nome)) { t_f(t, ",\"en\":"); t_js(t, g->en); } t_f(t, ",\"ver\":"); t_js(t, g->ver); t_f(t, ",\"uri\":"); t_js(t, g->uri);
    if (g->misurato) t_f(t, ",\"interni\":%lld,\"esterni\":%lld", (long long)g->interni, (long long)g->esterni);
    if (g->misurato && (g->agg[0] || g->agg[1])) t_f(t, ",\"agg\":[%lld,%lld]", (long long)g->agg[0], (long long)g->agg[1]);
    if (g->misurato && (g->dlc[0] || g->dlc[1])) t_f(t, ",\"dlc\":[%lld,%lld]", (long long)g->dlc[0], (long long)g->dlc[1]);
    if (g->misurato && g->ris) t_f(t, ",\"ris\":%lld", (long long)g->ris);
    if (g->prima[0]) t_f(t, ",\"prima\":\"%s\",\"dal\":%lld,\"al\":%lld", g->prima, (long long)g->dal, (long long)g->al);
    if (g->secondi >= 0) t_f(t, ",\"secondi\":%lld", (long long)g->secondi);
    if (g->ultima[0]) t_f(t, ",\"ultima\":\"%s\"", g->ultima);
    if (g->creata[0]) t_f(t, ",\"creata\":\"%s\"", g->creata);
    if (g->modo) t_f(t, ",\"modo\":\"%c\"", g->modo);
    t_f(t, ",\"parziale\":%d,\"hb\":%d,\"esterno\":%d,\"icona\":%d,\"sfondo\":%d}", g->parziale, g->hb, g->suEsterno, g->icona, g->sfondo);
  }
  t_f(t, "],\"programmi\":[");
  for (int i = 0; i < c->np; i++) {
    const Programma *g = &c->p[i]; t_f(t, "%s{\"file\":", i ? "," : ""); t_js(t, g->file); t_f(t, ",\"nome\":"); t_js(t, g->nome); t_f(t, ",\"id\":"); t_js(t, g->id); t_f(t, ",\"segno\":"); t_js(t, g->segno); t_f(t, ",\"ver\":"); t_js(t, g->ver);
    if (g->app[0]) t_f(t, ",\"app\":\"%s\"", g->app);
    t_f(t, ",\"da\":\"%c\",\"corre\":%d,\"letta\":\"%s\",\"posto\":", g->da, g->corre, g->letta == 'c' ? "c" : g->letta == 'f' ? "f" : g->letta == 'n' ? "n" : ""); t_js(t, g->posto); t_f(t, "%s%s}", g->vecchia ? ",\"vecchia\":1" : "", g->da != 'm' && si_riavvia(g->posto) ? ",\"riavvia\":1" : "");
  }
  t_f(t, "]"); diagnosi_json(c, t); t_f(t, "}");
}
void console_libera(Console *c) { free(c->t); free(c->p); free(c->e); memset(c, 0, sizeof *c); }
