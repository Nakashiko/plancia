/* Diagnosi: il registro degli errori, i programmi in funzione e l'avvio automatico di Payload Manager. Sola lettura.
   Dei messaggi d'errore esce solo il nome del gioco che si è chiuso: il resto può contenere acquisti e resta sulla console. */
#include "lettore.h"
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>
#ifndef PC
#include <sys/param.h>
#include <sys/sysctl.h>
#include <sys/time.h>
#include <sys/user.h>
#endif
static char *riga(char **q) { char *r = *q, *f; if (!r) return NULL; if ((f = strchr(r, '\n'))) { *f = 0; *q = f + 1; } else *q = NULL; return r; }
#define STORIA "/system_data/priv/error/history"
static int cifre(const char *s, int n) { for (int i = 0; i < n; i++) if (s[i] < '0' || s[i] > '9') return 0; return 1; }
/* CE-108255-1 */
static int codice_errore(const char *s) { return strlen(s) == 11 && s[0] >= 'A' && s[0] <= 'Z' && s[1] >= 'A' && s[1] <= 'Z' && s[2] == '-' && cifre(s + 3, 6) && s[9] == '-' && cifre(s + 10, 1); }
static int titolo(const char *s) { if (strlen(s) != 9) return 0; for (int i = 0; i < 4; i++) if (s[i] < 'A' || s[i] > 'Z') return 0; return cifre(s + 4, 5); }
static int dopo(const void *a, const void *b) { int64_t x = ((const Errore *)a)->t, y = ((const Errore *)b)->t; return x < y ? 1 : x > y ? -1 : strcmp(((const Errore *)a)->c, ((const Errore *)b)->c); }
static int un_errore(const char *p, Errore *e) {
  size_t n; char x[1200]; char *j = (char *)leggi_file(p, 65536, &n); if (!j) return 0;
  memset(e, 0, sizeof *e); int bene = 0;
  if (json_prendi(j, n, (const char *const[]){"shortError", NULL}, x, sizeof x) && codice_errore(x)) {
    strcpy(e->c, x);
    /* tick: microsecondi dal primo gennaio dell'anno 1, in tempo universale */
    if (json_prendi(j, n, (const char *const[]){"tick", NULL}, x, sizeof x) && strlen(x) == 17 && cifre(x, 17)) e->t = strtoll(x, NULL, 10) / 1000000 - 62135596800LL;
    if (json_prendi(j, n, (const char *const[]){"titleId", NULL}, x, sizeof x) && titolo(x)) strcpy(e->id, x);
    /* "26.08-14.42.00.01-…": il firmware di quel giorno è il secondo pezzo */
    if (json_prendi(j, n, (const char *const[]){"displayVersion", NULL}, x, sizeof x)) { const char *q = strchr(x, '-'); if (q && cifre(q + 1, 2) && q[3] == '.' && cifre(q + 4, 2)) { memcpy(e->fw, q + 1 + (q[1] == '0'), 5 - (q[1] == '0')); } }
    if (!strcmp(e->c, "CE-108255-1") && e->id[0] && strncmp(e->id, "NPXS", 4) && json_prendi(j, n, (const char *const[]){"messageBuffer", NULL}, x, sizeof x)) {
      char *r = strchr(x, '\n'); if (r) { r++; r[strcspn(r, "\r\n")] = 0; if (strlen(r) < sizeof e->n) strcpy(e->n, r); }
    }
    bene = e->t > 0;
  }
  free(j); return bene;
}
static void leggi_errori(Console *c) {
  char v[1024], p[600]; struct stat s; snprintf(v, sizeof v, "%s" STORIA, RADICE);
  if (stat(v, &s)) { c->errori_letti = 0; return; }
  if (c->errori_letti && c->errori_data == (int64_t)s.st_mtime) return; /* niente di nuovo: non rilegge */
  DIR *d = opendir(v); if (!d) { c->errori_letti = 0; return; }
  if (!c->e && !(c->e = calloc(MAX_ERRORI, sizeof *c->e))) { closedir(d); return; }
  c->ne = 0;
  for (struct dirent *f; (f = readdir(d)) && c->ne < MAX_ERRORI;) {
    size_t l = strlen(f->d_name); if (l < 6 || strcmp(f->d_name + l - 5, ".json") || snprintf(p, sizeof p, STORIA "/%s", f->d_name) >= (int)sizeof p) continue;
    if (un_errore(p, &c->e[c->ne])) c->ne++;
  }
  closedir(d); qsort(c->e, (size_t)c->ne, sizeof *c->e, dopo); c->errori_letti = 1;
  /* l'ora della cartella è in secondi: se è di adesso potrebbe arrivarci altro nello stesso secondo, quindi la prossima volta rilegge */
  c->errori_data = (int64_t)time(NULL) > (int64_t)s.st_mtime + 1 ? (int64_t)s.st_mtime : 0;
}
/* --- programmi in funzione --- */
#define LUNGO 19 /* la console taglia qui i nomi dei processi */
#define MAX_PROC 512
typedef struct { char nome[LUNGO + 1]; int64_t da; } Processo;
static int processi(Processo *o) { /* quanti; -1 se la console non li dice */
  int n = 0;
#ifdef PC
  size_t k; char *b = (char *)leggi_file("/processi", 65536, &k), *q = b; if (!b) return -1;
  for (char *r; n < MAX_PROC && (r = riga(&q));) { char nome[128]; long long da = 0; if (sscanf(r, "%127s %lld", nome, &da) < 1) continue; snprintf(o[n].nome, sizeof o[n].nome, "%.19s", nome); o[n++].da = da < 0 ? (int64_t)time(NULL) + da : da; }
  free(b);
#else
  int m[4] = {CTL_KERN, KERN_PROC, KERN_PROC_PROC, 0}; size_t k = 0; if (sysctl(m, 4, NULL, &k, NULL, 0)) return -1;
  k += 32 * sizeof(struct kinfo_proc); char *b = malloc(k); if (!b) return -1;
  if (sysctl(m, 4, b, &k, NULL, 0)) { free(b); return -1; }
  for (size_t i = 0; i + sizeof(int) <= k && n < MAX_PROC;) {
    struct kinfo_proc x; int l; memcpy(&l, b + i, sizeof l); if (l < (int)(offsetof(struct kinfo_proc, ki_comm) + sizeof x.ki_comm) || (size_t)l > k - i) break;
    memset(&x, 0, sizeof x); memcpy(&x, b + i, (size_t)l < sizeof x ? (size_t)l : sizeof x); i += (size_t)l;
    if (x.ki_stat == 5) continue; /* già finito */
    x.ki_comm[sizeof x.ki_comm - 1] = 0; snprintf(o[n].nome, sizeof o[n].nome, "%s", x.ki_comm); o[n++].da = (int64_t)x.ki_start.tv_sec;
  }
  free(b);
#endif
  return n ? n : -1;
}
/* "ShadowMountPlus" e "shadowmountplus.elf" sono lo stesso nome: restano solo lettere e cifre minuscole */
static void piatto(const char *s, size_t n, char *o, size_t m) { size_t k = 0; for (size_t i = 0; i < n && s[i] && k + 1 < m; i++) { char x = s[i]; if (x >= 'A' && x <= 'Z') x = (char)(x + 32); if ((x >= 'a' && x <= 'z') || (x >= '0' && x <= '9')) o[k++] = x; } o[k] = 0; }
static int stesso(const char *proc, const char *nome) {
  char a[64], b[200]; if (!nome[0]) return 0; size_t l = strlen(proc); const char *p = strrchr(proc, '.');
  if (p && p != proc && (!strncmp(p, ".elf", strlen(p)) || !strncmp(p, ".bin", strlen(p)))) l = (size_t)(p - proc);
  piatto(proc, l, a, sizeof a); piatto(nome, strlen(nome), b, sizeof b); if (strlen(a) < 3) return 0;
  return !strcmp(a, b) || (strlen(proc) >= LUNGO && !strncmp(a, b, strlen(a)));
}
/* 1 in funzione, 0 no, 2 non si può dire: c'è un programma che non ha dichiarato il suo nome, e potrebbe essere questo */
static int corre(const Processo *r, int n, const char *posto, const Programma *g) {
  if (n < 0) return 2;
  int ignoti = 0;
  for (int i = 0; i < n; i++) { if (stesso(r[i].nome, posto) || (g && (stesso(r[i].nome, g->nome) || stesso(r[i].nome, g->id)))) return 1; ignoti |= !strcmp(r[i].nome, "payload.elf"); }
  return ignoti ? 2 : 0;
}
static void leggi_avvio(Console *c, const Processo *r, int nr) {
  size_t n; c->na = 0; c->avvio_letto = c->avvio_spento = c->avvio_attesa = 0; long attesa = 0;
  char *b = (char *)leggi_file("/data/pldmgr/autoload.txt", 65536, &n), *q = b; if (!b) return;
  c->avvio_letto = 1; char *f = (char *)leggi_file("/data/pldmgr/pldmgr_config.txt", 65536, &n);
  if (f) { char *x; c->avvio_spento = strstr(f, "AUTOLOAD_ENABLED=0") != NULL; if ((x = strstr(f, "AUTOLOAD_DELAY="))) attesa = strtol(x + 15, NULL, 10) * 1000; free(f); }
  for (char *l; (l = riga(&q));) {
    l[strcspn(l, "\r")] = 0; if (*l == '!') { long x = strtol(l + 1, NULL, 10); if (x > 0 && x < 3600000) attesa += x; continue; }
    char da = !strncmp(l, "repo/", 5) ? 'r' : !strncmp(l, "local/", 6) ? 'l' : 0; if (!da) continue;
    const char *posto = l + (da == 'r' ? 5 : 6); size_t k = strlen(posto); if (!k || k >= sizeof c->a->posto || strchr(posto, '/') || c->na >= MAX_AVVIO) continue;
    Avvio *a = &c->a[c->na++]; memset(a, 0, sizeof *a); a->da = da; strcpy(a->posto, posto);
    const Programma *g = NULL; for (int i = 0; i < c->np && !g; i++) if (c->p[i].da == da && !strcmp(c->p[i].posto, posto)) g = &c->p[i];
    a->posto[strcspn(a->posto, "@")] = 0; strcpy(a->nome, g ? g->nome : a->posto); a->manca = !g; a->corre = corre(r, nr, a->posto, g);
  }
  free(b);
  /* Payload Manager li avvia uno per volta con le sue pause: finché non ha finito, un programma assente non è un guasto */
  for (int i = 0; i < nr; i++) if (stesso(r[i].nome, "pldmgr")) { int64_t da = r[i].da, ora = (int64_t)time(NULL); if (da > 0 && da <= ora && ora - da < attesa / 1000 + 60) c->avvio_attesa = 1; }
}
static int suo(const Processo *r, const char *posto, const Programma *g) { return stesso(r->nome, posto) || (g && (stesso(r->nome, g->nome) || stesso(r->nome, g->id))); }
/* In funzione c'è ancora la versione di prima: tutte le sue copie sono partite quando il file era un altro.
   Se due programmi dell'elenco possono essere lo stesso processo non si sa da quale file è nato, quindi non si dice. */
static int di_prima(const Console *c, int i, const Processo *r, int n, const char *posto) {
  const Programma *g = &c->p[i]; int64_t nato = 0; if (g->corre != 1 || g->data <= 0 || g->data > (int64_t)time(NULL) + 60) return 0;
  for (int k = 0; k < n; k++) if (suo(&r[k], posto, g)) {
    if (r[k].da <= 0) return 0;
    if (r[k].da > nato) nato = r[k].da;
    for (int j = 0; j < c->np; j++) { char x[64]; if (j == i) continue; snprintf(x, sizeof x, "%.63s", c->p[j].posto); x[strcspn(x, "@")] = 0; if (suo(&r[k], x, &c->p[j])) return 0; }
  }
  return nato > 0 && g->data > nato + 5;
}
/* Quelli che, avviati di nuovo, chiudono da soli la copia di prima e danno al processo il loro nome: letto nei loro sorgenti.
   Payload Manager non ferma mai un programma: per gli altri un secondo avvio lascerebbe due copie, o non si potrebbe controllare. */
int si_riavvia(const char *posto) {
  static const char *const S[] = {"nanodns", "shadowmountplus", "zftpd", "plancia"}; char a[64]; piatto(posto, strcspn(posto, "@"), a, sizeof a);
  for (size_t i = 0; i < sizeof S / sizeof *S; i++) if (!strcmp(a, S[i])) return 1;
  return 0;
}
int nati(const char *posto, int64_t *t, int max) {
  char x[64]; snprintf(x, sizeof x, "%.63s", posto); x[strcspn(x, "@")] = 0; Processo *r = malloc(MAX_PROC * sizeof *r); int n = r ? processi(r) : -1, k = 0;
  for (int i = 0; i < n && k < max; i++) if (stesso(r[i].nome, x)) t[k++] = r[i].da;
  free(r); return n < 0 ? -1 : k;
}
static int file_cambiato(const Programma *g) {
  char p[600], v[1024]; struct stat s; if (g->data <= 0) return 0;
  snprintf(p, sizeof p, "/data/pldmgr/payloads/%s%s/%s", g->da == 'r' ? "repo/" : g->da == 'l' ? "local/" : "", g->posto, g->file); if (!percorso(v, sizeof v, p)) return 0;
  return stat(v, &s) || (int64_t)s.st_mtime != g->data;
}
int leggi_vivo(Console *c) {
  static Processo r[MAX_PROC]; int n = processi(r), nuovo = 0;
  for (int i = 0; i < c->np; i++) { char x[64]; Programma *g = &c->p[i]; snprintf(x, sizeof x, "%.63s", g->posto); x[strcspn(x, "@")] = 0; g->corre = corre(r, n, x, g); g->vecchia = di_prima(c, i, r, n, x); nuovo |= file_cambiato(g); }
  leggi_avvio(c, r, n); leggi_errori(c); return nuovo;
}
/* --- quando cambia una versione: una riga per titolo (codice, versione, ultima volta vista, versione di prima, ultima volta che ho visto quella, prima volta che ho visto questa).
   Senza questa nota non si può dire se un'app ha cominciato a chiudersi dopo un aggiornamento: la console non lo scrive. --- */
#define NOTA "/data/plancia/versioni"
typedef struct { char id[10], ver[16], prima[16]; int64_t vista, dal, al; } Vista;
/* se il pacchetto è stato riscritto in quel periodo, il momento è quello */
static void momento(Vista *x) {
  static const char *const D[] = {"/user/app", "/mnt/ext0/user/app", "/mnt/ext1/user/app"}; char p[96], v[1024]; struct stat s;
  for (int i = 0; i < 3; i++) { snprintf(p, sizeof p, "%s/%s/app.pkg", D[i], x->id); if (percorso(v, sizeof v, p) && !stat(v, &s) && (int64_t)s.st_mtime > x->dal && (int64_t)s.st_mtime < x->al) { x->dal = x->al = (int64_t)s.st_mtime; return; } }
}
void versioni_ricorda(Console *c) {
  static const Vista VUOTA; size_t n; int k = 0, scrivi = 0; int64_t ora = (int64_t)time(NULL); Vista *l = calloc(MAX_TITOLI, sizeof *l); if (!l) return;
  char *b = (char *)leggi_file(NOTA, 1 << 18, &n), *q = b;
  for (char *r; b && k < MAX_TITOLI && (r = riga(&q));) {
    Vista x = VUOTA; long long a, d = 0, e = 0; int m = sscanf(r, "%9[A-Z0-9] %15[0-9.] %lld %15[0-9.] %lld %lld", x.id, x.ver, &a, x.prima, &d, &e);
    if ((m != 3 && m != 6) || strlen(x.id) != 9 || a <= 0 || (m == 6 && (d <= 0 || e < d))) continue;
    if (m == 3) x.prima[0] = 0;
    x.vista = a; x.dal = d; x.al = e; l[k++] = x;
  }
  free(b);
  for (int i = 0; i < c->n; i++) {
    Titolo *t = &c->t[i]; if (!t->ver[0] || strspn(t->ver, "0123456789.") != strlen(t->ver)) continue;
    int j = 0; while (j < k && strcmp(l[j].id, t->id)) j++;
    if (j == k) { if (k == MAX_TITOLI) continue; k++; l[j] = VUOTA; memcpy(l[j].id, t->id, 10); strcpy(l[j].ver, t->ver); l[j].vista = ora; scrivi = 1; }
    else if (strcmp(l[j].ver, t->ver)) { Vista *x = &l[j]; strcpy(x->prima, x->ver); strcpy(x->ver, t->ver); x->dal = x->vista < ora ? x->vista : ora; x->al = x->vista = ora; momento(x); scrivi = 1; }
    else if (ora - l[j].vista > 600 || l[j].vista > ora) { l[j].vista = ora; scrivi = 1; }
    if (l[j].prima[0]) { strcpy(t->prima, l[j].prima); t->dal = l[j].dal; t->al = l[j].al; }
  }
  char v[1024], w[1040]; struct stat s;
  if (scrivi && percorso(v, sizeof v, "/data/plancia") && (!lstat(v, &s) || !mkdir(v, 0777)) && !lstat(v, &s) && S_ISDIR(s.st_mode) && percorso(v, sizeof v, NOTA)) {
    snprintf(w, sizeof w, "%s.n", v); int f = open(w, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0666); FILE *o = f < 0 ? NULL : fdopen(f, "w"); if (!o && f >= 0) close(f);
    if (o) {
      for (int i = 0; i < k; i++) { const Vista *x = &l[i]; fprintf(o, "%s %s %lld", x->id, x->ver, (long long)x->vista); if (x->prima[0]) fprintf(o, " %s %lld %lld", x->prima, (long long)x->dal, (long long)x->al); fputc('\n', o); }
      int male = ferror(o); male |= fclose(o) != 0; if (male || rename(w, v)) unlink(w); /* quella di prima resta intera */
    }
  }
  free(l);
}
void diagnosi_json(const Console *c, Testo *t) {
  t_f(t, ",\"indirizzo\":\"%s\",\"avvio\":", c->indirizzo);
  if (!c->avvio_letto) t_f(t, "null");
  else {
    t_f(t, "{\"spento\":%s,\"attesa\":%s,\"voci\":[", c->avvio_spento ? "true" : "false", c->avvio_attesa ? "true" : "false");
    for (int i = 0; i < c->na; i++) { const Avvio *a = &c->a[i]; t_f(t, "%s{\"posto\":", i ? "," : ""); t_js(t, a->posto); t_f(t, ",\"nome\":"); t_js(t, a->nome); t_f(t, ",\"corre\":%d,\"manca\":%d}", a->corre, a->manca); }
    t_f(t, "]}");
  }
  t_f(t, ",\"errori\":"); if (!c->errori_letti) { t_f(t, "null"); return; }
  t_f(t, "[");
  for (int i = 0; i < c->ne; i++) { const Errore *e = &c->e[i]; t_f(t, "%s{\"c\":\"%s\",\"id\":\"%s\",\"t\":%lld,\"fw\":\"%s\"", i ? "," : "", e->c, e->id, (long long)e->t, e->fw); if (e->n[0]) { t_f(t, ",\"n\":"); t_js(t, e->n); } t_f(t, "}"); }
  t_f(t, "]");
}
