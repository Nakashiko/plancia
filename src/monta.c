/* Mettere al suo posto un'app scaricata dal catalogo: lo zip si apre in una cartella d'appoggio e si controlla per intero prima di toccare i giochi.
   Un'app nuova entra in /data/homebrew con un solo spostamento: ShadowMountPlus non la vede mai a metà.
   Un aggiornamento sostituisce, uno per uno, i file della versione nuova dentro la cartella che c'è già: quello che ci ha messo l'utente (giochi, impostazioni, salvataggi) resta dov'è, e la cartella montata è sempre la stessa.
   I file sostituiti vanno in plancia/prima/<codice>: se qualcosa va storto tornano al loro posto. Alla fine lì restano solo quelli piccoli, fino al prossimo aggiornamento. */
#include "file.h"
#include "zip.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define CASA "/data/homebrew"
#define PICCOLO (1 << 20)
volatile int64_t MONTA_FATTI, MONTA_TUTTI;
static volatile int MAI = 0;
static int cartelle(const char *base, char *p) { /* crea la strada di p, da base in giù. 0 = fatto */
  for (char *c = p + strlen(base) + 1; (c = strchr(c, '/')); c++) { *c = 0; int e = mkdir(p, 0777) && errno != EEXIST; if (!e) (void)!chmod(p, 0777); *c = '/'; if (e) return -1; }
  return 0;
}
static int suo(const char *cartella, const char *id) { /* la scheda dentro la cartella porta questo codice? */
  char v[LUNGO + 32], t[16]; size_t n; snprintf(v, sizeof v, "%s/sce_sys/param.json", cartella); char *j = (char *)leggi_file(v, 1 << 20, &n); int r = j && json_prendi(j, n, (const char *const[]){"titleId", NULL}, t, sizeof t) && !strcmp(t, id); free(j); return r;
}
int monta_aperta(const char *id) { /* 1 aperta, 0 chiusa, -1 non si sa. Un'app aperta ha la sua cartella <codice>_<n> in /mnt/sandbox */
  char a[LUNGO]; DIR *d = percorso(a, sizeof a, "/mnt/sandbox") ? opendir(a) : NULL; if (!d) return -1; int r = 0; size_t l = strlen(id);
  for (struct dirent *e; (e = readdir(d));) if (!strncmp(e->d_name, id, l) && (!e->d_name[l] || e->d_name[l] == '_')) r = 1;
  closedir(d); return r;
}
/* dove va: la cartella da cui l'app è già installata, o una nuova. agg: ce n'è già una */
const char *monta_dove(const char *id, char o[LUNGO], int *agg) {
  Origine *g = calloc(256, sizeof *g); if (!g) return "memoria"; int n = origini(g, 256), mie = 0; const char *e = n < 0 ? "incerto" : NULL; char a[LUNGO], su[LUNGO]; struct stat s; *agg = 0; o[0] = 0;
  for (int i = 0; i < n && !e; i++) if (!strcmp(g[i].id, id)) {
    if (percorso(a, sizeof a, g[i].via) && !lstat(a, &s) && !S_ISDIR(s.st_mode)) e = "app_immagine"; else if (mie++ && strcmp(o, g[i].via)) e = "incerto"; else snprintf(o, LUNGO, "%s", g[i].via);
  }
  for (int i = 0; i < n && !e && mie; i++) if (strcmp(g[i].id, id)) { size_t l = strlen(o); if (!strncmp(g[i].via, o, l) && (!g[i].via[l] || g[i].via[l] == '/')) e = "app_condivisa"; }
  free(g); if (e) return e;
  if (!mie) { if (titolo_presente(id)) return "app_pacchetto"; snprintf(o, LUNGO, CASA "/%s", id); }
  if (!pulita(o) || !strcmp(o, CASA)) return "percorso";
  if (!(e = cartella_ok(o))) { *agg = 1; return suo(o, id) ? NULL : "esiste"; } /* una cartella con quel nome che non è lei non si tocca */
  if (strcmp(e, "sparito")) return e;
  snprintf(su, sizeof su, "%s", o); *strrchr(su, '/') = 0; e = cartella_ok(su); return e && !strcmp(e, "sparito") && !strcmp(su, CASA) ? NULL : e;
}
/* --- sostituire i file, e saper tornare indietro --- */
typedef struct { size_t l; const char *o, *p; Testo nuovi; } Fondi; /* o: la cartella dell'app; p: dove vanno quelli di prima */
static const char *fondi(const char *v, const struct stat *s, int dove, void *x) {
  Fondi *k = x; char d[LUNGO * 2], q[LUNGO * 2]; struct stat z, w; if (dove == 2) return NULL; if (snprintf(d, sizeof d, "%s%s", k->o, v + k->l) >= (int)sizeof d || snprintf(q, sizeof q, "%s%s", k->p, v + k->l) >= (int)sizeof q) return "nome"; (void)s;
  if (dove == 1) { if (!lstat(d, &z)) { if (!S_ISDIR(z.st_mode)) return "collegamento"; } else { if (mkdir(d, 0777)) return perche(errno); (void)!chmod(d, 0777); } return mkdir(q, 0777) && errno != EEXIST ? perche(errno) : NULL; }
  ricevo_tocca();
  if (!lstat(d, &z)) { if (!S_ISREG(z.st_mode)) return "collegamento"; if (lstat(q, &w) && muovi(d, q)) return perche(errno); } /* se è già di là, questo lavoro era stato interrotto: quello buono è quello */
  else t_piu(&k->nuovi, d, strlen(d) + 1);
  return muovi(v, d) ? perche(errno) : NULL;
}
static const char *rimetti(const char *v, const struct stat *s, int dove, void *x) { Fondi *k = x; char d[LUNGO * 2]; (void)s; if (dove == 2) { rmdir(v); return NULL; } if (!dove && snprintf(d, sizeof d, "%s%s", k->o, v + k->l) < (int)sizeof d && muovi(v, d)) return perche(errno); return NULL; }
static const char *sfoltisci(const char *v, const struct stat *s, int dove, void *x) { (void)x; if (dove == 2) rmdir(v); else if (!dove && s->st_size > PICCOLO) unlink(v); return NULL; }
static int prima_via(const char *app, const char *id, char *o, size_t m, char *nota, size_t mn) { char b[LUNGO]; return appoggio_via(app, b, sizeof b, "prima") && snprintf(o, m, "%s/%s", b, id) < (int)m && snprintf(nota, mn, "%s/%s.corso", b, id) < (int)mn; }
static int nota_leggi(const char *nota, char *b, size_t m) { int f = open(nota, O_RDONLY | O_NOFOLLOW); ssize_t k = f < 0 ? -1 : read(f, b, m - 1); if (f >= 0) close(f); b[k > 0 ? k : 0] = 0; return k > 0; }
static int scrivi_tutto(const char *via, const char *b, size_t n) { int f = open(via, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0666), e = f < 0; for (size_t i = 0; !e && i < n;) { ssize_t k = write(f, b + i, n - i); if (k < 0 && errno == EINTR) continue; if (k <= 0) e = 1; else i += (size_t)k; } if (!e && fsync(f)) e = 1; if (f >= 0 && close(f)) e = 1; if (e) unlink(via); return e; }
void monta_ripara(const char *id, const char *lavoro) { /* un aggiornamento lasciato a metà e che nessuno finirà: tornano i file di prima */
  char o[LUNGO], v[LUNGO], p[LUNGO + 16], nota[LUNGO + 24], b[64]; int agg; if (monta_dove(id, o, &agg) || !agg || !percorso(v, sizeof v, o) || !prima_via(o, id, p, sizeof p, nota, sizeof nota) || !nota_leggi(nota, b, sizeof b) || strcmp(b, lavoro)) return;
  Fondi k = {strlen(p), v, NULL, {0}}; if (!percorri(p, rimetti, &k, &MAI, 0, NULL)) unlink(nota);
}
static int per_nome(const void *a, const void *b) { return strcmp(*(char *const *)a, *(char *const *)b); }
static const char *sostituisci(const char *da, const char *app, const char *vera, const char *id, const char *lavoro, char **nomi, int n, const char *ricevuta) {
  char p[LUNGO + 16], nota[LUNGO + 24], b[64] = "", *c; struct stat s; const char *e; if (!prima_via(app, id, p, sizeof p, nota, sizeof nota)) return "nome";
  c = strrchr(p, '/'); *c = 0; int male = mkdir(p, 0777) && errno != EEXIST; *c = '/'; if (male) return perche(errno);
  if (!nota_leggi(nota, b, sizeof b) || strcmp(b, lavoro)) { if (!lstat(p, &s) && (e = percorri(p, togli, NULL, &MAI, 0, NULL))) return e; if (scrivi_tutto(nota, lavoro, strlen(lavoro))) return "disco"; }
  if (mkdir(p, 0777) && errno != EEXIST) return perche(errno);
  Fondi k = {strlen(da), vera, p, {0}}; e = percorri(da, fondi, &k, &MAI, 0, NULL); if (!e && k.nuovi.rotto) e = "memoria";
  if (e) { /* indietro: prima i vecchi al loro posto, poi via quelli che non c'erano */
    Fondi r = {strlen(p), vera, NULL, {0}}; int bene = !percorri(p, rimetti, &r, &MAI, 0, NULL); for (size_t i = 0; bene && i < k.nuovi.n; i += strlen(k.nuovi.s + i) + 1) unlink(k.nuovi.s + i);
    if (bene) unlink(nota);
    free(k.nuovi.s); return bene ? e : "a_meta";
  }
  free(k.nuovi.s);
  size_t l; char *v = (char *)leggi_file(ricevuta, 16 << 20, &l), *t = v ? realloc(v, l + 1) : NULL; /* i file messi da noi l'altra volta, mai toccati, che la versione nuova non ha più */
  if (t) { v = t; v[l] = 0; for (char *r = v, *f; *r; r = f) { f = r + strcspn(r, "\n"); if (*f) *f++ = 0; char *q = strchr(r, '\t'), d[LUNGO * 2], z[LUNGO * 2]; if (!q) continue; q++; if (!*q || q[0] == '/' || strstr(q, "..") || bsearch(&q, nomi, (size_t)n, sizeof *nomi, per_nome)) continue;
    if (snprintf(d, sizeof d, "%s/%s", vera, q) < (int)sizeof d && snprintf(z, sizeof z, "%s/%s", p, q) < (int)sizeof z && !lstat(d, &s) && S_ISREG(s.st_mode) && s.st_size == strtoll(r, NULL, 10) && !cartelle(p, z)) (void)!muovi(d, z); } }
  free(v); unlink(nota); percorri(p, sfoltisci, NULL, &MAI, 1, NULL); return NULL;
}
const char *monta(int f, const char *id, const char *lavoro, volatile int *basta) {
  Zip z; const char *e = zip_apri(&z, f); if (e) return e;
  char app[LUNGO], vera[LUNGO], t[LUNGO], da[LUNGO + 16], v[LUNGO * 2], ric[64], su[LUNGO], x[16] = ""; int agg, sceda = -1, trovate = 0, nf = 0; size_t pre = 0; int64_t tot = 0, l, tt; char **nomi = NULL; Testo r = {0}; struct stat s; MONTA_FATTI = MONTA_TUTTI = 0;
  for (int i = 0; i < z.n; i++) { /* l'app è l'unica cartella con la scheda e il programma, al massimo tre livelli sotto */
    const char *n = z.v[i].n; size_t k = strlen(n); int fondo = 0; if (z.v[i].cartella || k < 18 || strcmp(n + k - 18, "sce_sys/param.json") || (k > 18 && n[k - 19] != '/')) continue; for (size_t j = 0; j < k - 18; j++) fondo += n[j] == '/'; if (fondo > 3) continue;
    for (int j = 0; j < z.n; j++) if (!strncmp(z.v[j].n, n, k - 18) && !strcmp(z.v[j].n + k - 18, "eboot.bin")) { trovate++; sceda = i; pre = k - 18; break; }
  }
  if (trovate != 1) e = "app_manca";
  if (!e) { const ZVoce *c = z.v + sceda; char *j = c->larga > 0 && c->larga <= 1 << 20 ? malloc((size_t)c->larga) : NULL; e = j ? zip_estrai(&z, c, -1, (uint8_t *)j, basta, NULL) : "zip"; if (!e && (!json_prendi(j, (size_t)c->larga, (const char *const[]){"titleId", NULL}, x, sizeof x) || strcmp(x, id))) e = "app_altra"; free(j); }
  if (!e && !(nomi = calloc((size_t)z.n + 1, sizeof *nomi))) e = "memoria";
  for (int i = 0; i < z.n && !e; i++) if (!z.v[i].cartella && !strncmp(z.v[i].n, z.v[sceda].n, pre)) { nomi[nf++] = z.v[i].n + pre; if (z.v[i].larga > (1LL << 40) - tot) e = "zip"; else tot += z.v[i].larga; t_f(&r, "%lld\t%s\n", (long long)z.v[i].larga, z.v[i].n + pre); }
  MONTA_TUTTI = tot; if (!e) { qsort(nomi, (size_t)nf, sizeof *nomi, per_nome); for (int i = 1; i < nf; i++) if (!strcmp(nomi[i], nomi[i - 1])) e = "zip"; }
  if (!e && !(e = monta_dove(id, app, &agg))) {
    snprintf(su, sizeof su, "%s", app); *strrchr(su, '/') = 0; if (!strcmp(su, CASA) && percorso(v, sizeof v, CASA) && !mkdir(v, 0777)) (void)!chmod(v, 0777);
    if ((e = cartella_ok(su)) || (e = appoggio(app, t, sizeof t, "monto"))) { } else if (spazio_disco(t, &l, &tt) >= 0 && tot + MARGINE(app) > l) e = "spazio"; else { snprintf(da, sizeof da, "%s/%s", t, id); if (mkdir(da, 0777)) e = perche(errno); else (void)!chmod(da, 0777); }
    for (int i = 0; i < z.n && !e; i++) if (!z.v[i].cartella && !strncmp(z.v[i].n, z.v[sceda].n, pre)) {
      if (snprintf(v, sizeof v, "%s/%s", da, z.v[i].n + pre) >= LUNGO + 200) { e = "nome"; break; }
      if (cartelle(da, v)) { e = perche(errno); break; }
      int g = open(v, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0777); if (g < 0) { e = perche(errno); break; }
      e = zip_estrai(&z, z.v + i, g, NULL, basta, &MONTA_FATTI); if (!e) { (void)!fchmod(g, 0777); if (fsync(g)) e = perche(errno); } if (close(g) && !e) e = perche(errno);
    }
    /* da qui è questione di un attimo: nessun altro lavoro sui file, app chiusa, e tutto come quando ho guardato */
    for (int preso = 0; !e && !preso;) { if (*basta) e = "fermato"; else if (rimuovi_attiva() || !ricevo_prendi()) usleep(200000); else if (rimuovi_attiva()) ricevo_lascia(); else preso = 1; }
    if (!e) {
      char ora[LUNGO]; int a2; if (!(e = monta_dove(id, ora, &a2)) && (strcmp(ora, app) || a2 != agg)) e = "cambiato_qui"; if (!e && agg && (a2 = monta_aperta(id))) e = a2 > 0 ? "app_aperta" : "incerto"; snprintf(ric, sizeof ric, "/data/plancia/app/%s", id);
      if (!e && !percorso(vera, sizeof vera, app)) e = "nome";
      if (!e) e = agg ? sostituisci(da, app, vera, id, lavoro, nomi, nf, ric) : muovi(da, vera) ? perche(errno) : NULL;
      if (!e && percorso(v, sizeof v, "/data/plancia") && (!mkdir(v, 0777) || errno == EEXIST) && percorso(v, sizeof v, "/data/plancia/app") && (!mkdir(v, 0777) || errno == EEXIST) && !lstat(v, &s) && S_ISDIR(s.st_mode) && percorso(v, sizeof v, ric) && !r.rotto && r.s) (void)!scrivi_tutto(v, r.s, r.n);
      ricevo_lascia();
    }
    if (appoggio_via(app, t, sizeof t, "monto") && !lstat(t, &s) && S_ISDIR(s.st_mode)) percorri(t, togli, NULL, &MAI, 0, NULL);
  }
  free(r.s); free(nomi); zip_chiudi(&z); return e;
}
