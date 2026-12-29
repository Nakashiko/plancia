/* Il catalogo delle app homebrew: quello pubblico di prosperostore.net (progetto ps5-homebrew-catalog, GPL-3.0), fatto per essere letto anche da altri programmi.
   Si usa solo se è firmato da chi lo cura: l'elenco delle impronte (manifest.json) porta una firma Ed25519, e ogni altro file deve avere l'impronta scritta lì. Un elenco più vecchio di uno già visto si rifiuta.
   Restano fuori i negozi che distribuiscono giochi in commercio e i programmi che li scaricano da torrent e simili. */
#include "file.h"
#include "rete.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <mbedtls/sha256.h>
#define SITO "https://prosperostore.net/api/v1/"
#define DURA (3 * 3600)
#define NOTATO "/data/plancia/catalogo"
#ifdef PC
const char *NEGOZIO_CHIAVE;
#endif
static const char *const CHIAVI[] = {"87391bf1698ecef101bf5e29dc8585ee5947d571e19470de7411c5d3b137b5cf", "509bcfab7edfb4e5ed23639488517c6ef2657c13b6b7f2bf699c8989d9b0dd7b"}; /* quella in uso e quella di scorta */
static pthread_mutex_t N = PTHREAD_MUTEX_INITIALIZER; static char *IMPRONTE, *ELENCO; static time_t LETTO;
static int fuori(const char *id, const char *categoria) {
  static const char *const SI[] = {"PPSA92000", "PPSA99000", "PPSA99490"}, *const NO[] = {"PPSA83626", "PPSA97630", "PTDL00000"}; /* negozi di solo homebrew; programmi per torrent e debrid */
  for (size_t i = 0; i < sizeof NO / sizeof *NO; i++) if (!strncmp(id, NO[i], 9)) return 1;
  if (strcmp(categoria, "store")) return 0;
  for (size_t i = 0; i < sizeof SI / sizeof *SI; i++) if (!strcmp(id, SI[i])) return 0;
  return 1;
}
static void in_byte(const char *s, uint8_t o[32]) { for (int i = 0; i < 32; i++) { unsigned x = 0; sscanf(s + i * 2, "%2x", &x); o[i] = (uint8_t)x; } }
static int autentico(const char *b, size_t n, const uint8_t *firma) {
  uint8_t k[32]; int r = 0;
#ifdef PC
  if (NEGOZIO_CHIAVE) { if (strlen(NEGOZIO_CHIAVE) != 64) return 0; in_byte(NEGOZIO_CHIAVE, k); return firma_ok(k, firma, b, n); }
#endif
  for (int i = 0; i < 2 && !r; i++) { in_byte(CHIAVI[i], k); r = firma_ok(k, firma, b, n); } return r;
}
static long visto(long nuovo) { /* il numero più alto accettato finora; nuovo > 0: lo annota */
  char v[LUNGO], b[24]; size_t n; char *t = (char *)leggi_file(NOTATO, 64, &n); long r = 0; if (t) { snprintf(b, sizeof b, "%.*s", (int)(n < 20 ? n : 20), t); r = atol(b); free(t); }
  if (nuovo > r && percorso(v, sizeof v, "/data/plancia")) { mkdir(v, 0777); if (percorso(v, sizeof v, NOTATO)) { int f = open(v, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0666); if (f >= 0) { n = (size_t)snprintf(b, sizeof b, "%ld", nuovo); (void)!write(f, b, n); close(f); } } }
  return r;
}
static const char *impronte(void) { /* scarica e controlla la firma. Con N preso */
  const char *e = NULL; int st; size_t n, m; char *b = scarica_testo(SITO "manifest.json", 4 << 20, &e, &st, &n); if (!b) return e; char *f = scarica_testo(SITO "manifest.sig", 256, &e, &st, &m); if (!f) { free(b); return e; }
  char x[24]; long s; if (m != 64 || strlen(b) != n || !autentico(b, n, (uint8_t *)f)) e = "firma"; else if (!j_testo(b, "sequence", x, sizeof x) || (s = atol(x)) <= 0) e = "sito"; else if (s < visto(s)) e = "negozio_vecchio";
  free(f); if (e) { free(b); return e; } free(IMPRONTE); IMPRONTE = b; return NULL;
}
static char *file_firmato(const char *nome, size_t max, const char **e) { /* un file del catalogo con la sua impronta giusta. Con N preso */
  for (int giro = 0; giro < 2; giro++) {
    char k[80], u[160], x[65]; int st; size_t n; uint8_t h[32]; if ((giro || !IMPRONTE) && (*e = impronte())) return NULL;
    const char *f = j_chiave(IMPRONTE, "files"); if (!f || !j_testo(f, nome, k, sizeof k) || strlen(k) != 64) { *e = "non_in_catalogo"; continue; }
    snprintf(u, sizeof u, SITO "%s", nome); char *b = scarica_testo(u, max, e, &st, &n); if (!b) return NULL;
    if (!mbedtls_sha256((uint8_t *)b, n, h, 0)) { for (int i = 0; i < 32; i++) snprintf(x + i * 2, 3, "%02x", h[i]); if (!strcasecmp(x, k) && strlen(b) == n) return b; }
    free(b); *e = "firma"; /* forse il catalogo è appena cambiato: si rilegge una volta l'elenco delle impronte */
  }
  return NULL;
}
static int id_buono(const char *s) { size_t n = strlen(s); if (n < 9 || n > 60) return 0; for (size_t i = 0; i < n; i++) if (i < 4 ? !(s[i] >= 'A' && s[i] <= 'Z') : i < 9 ? !(s[i] >= '0' && s[i] <= '9') : !(s[i] >= '0' && s[i] <= '9') && !((s[i] | 32) >= 'a' && (s[i] | 32) <= 'z') && s[i] != '-') return 0; return n == 9 || s[9] == '-'; }
static void voci(const char *j, const char *lista, Testo *o, int *q) {
  const char *a = j_chiave(j, lista); if (!a || *a != '[') return;
  for (a = j_vuoti(a + 1); *a == '{' && *q < 4000;) {
    const char *f = j_salta(a); if (!f) break;
    char id[64], cat[32], x[700], y[40]; j_testo(a, "category", cat, sizeof cat); if (j_testo(a, "id", id, sizeof id) && id_buono(id) && !fuori(id, cat) && j_testo(a, "status", x, sizeof x) && !strcmp(x, "available")) {
      static const char *const K[][2] = {{"titleid", "t"}, {"name", "n"}, {"description", "d"}, {"author", "a"}, {"version", "v"}, {"released", "r"}, {"sandbox", "s"}};
      t_f(o, "%s{\"id\":\"%s\",\"c\":", (*q)++ ? "," : "", id); t_js(o, cat); for (size_t i = 0; i < sizeof K / sizeof *K; i++) { j_testo(a, K[i][0], x, sizeof x); if (!strcmp(x, "null")) x[0] = 0; t_f(o, ",\"%s\":", K[i][1]); t_js(o, x); }
      y[0] = 0; if (j_testo(a, "content_version", x, sizeof x)) versione(x, y, sizeof y); t_f(o, ",\"cv\":"); t_js(o, y); j_testo(a, "size", x, sizeof x); t_f(o, ",\"b\":%lld", strtoll(x, NULL, 10)); j_testo(a, "downloads", x, sizeof x); t_f(o, ",\"p\":%lld", strtoll(x, NULL, 10));
      j_testo(a, "format", x, sizeof x); t_f(o, ",\"z\":%d", !strcmp(x, "zip")); if (j_testo(a, "icon_small", x, sizeof x) && !strncmp(x, SITO "icons/", sizeof SITO + 5) && !strpbrk(x, "\"'<> ")) { t_f(o, ",\"i\":"); t_js(o, x); } t_f(o, "}");
    }
    a = j_vuoti(f); if (*a == ',') a = j_vuoti(a + 1);
  }
}
int negozio_elenco(Testo *o) {
  pthread_mutex_lock(&N); const char *e = NULL; time_t ora = time(NULL);
  if (!ELENCO || ora - LETTO > DURA || ora < LETTO) {
    free(IMPRONTE); IMPRONTE = NULL; char *b = file_firmato("index.json", 8 << 20, &e); if (b) { Testo t = {0}; int q = 0; t_f(&t, "{\"app\":["); voci(b, "apps", &t, &q); voci(b, "shared", &t, &q); t_f(&t, "]}"); t_piu(&t, "", 1); free(b); if (t.rotto || !q) { free(t.s); e = t.rotto ? "memoria" : "sito"; } else { free(ELENCO); ELENCO = t.s; LETTO = ora; e = NULL; } }
  }
  int c = ELENCO != NULL; if (c) t_piu(o, ELENCO, strlen(ELENCO)); pthread_mutex_unlock(&N); return c ? 200 : dice(o, 409, e); /* se oggi non risponde, vale l'ultimo letto */
}
char *negozio_scheda(const char *id, const char **e) {
  char n[80], x[64], cat[32]; if (!id_buono(id)) { *e = "percorso"; return NULL; } snprintf(n, sizeof n, "apps/%s.json", id); pthread_mutex_lock(&N); char *b = file_firmato(n, 1 << 20, e); pthread_mutex_unlock(&N); if (!b) return NULL;
  j_testo(b, "category", cat, sizeof cat); if (!j_testo(b, "id", x, sizeof x) || strcmp(x, id) || fuori(id, cat) || !j_testo(b, "status", x, sizeof x) || strcmp(x, "available")) { free(b); *e = "non_in_catalogo"; return NULL; } *e = NULL; return b;
}
void negozio_fine(void) { pthread_mutex_lock(&N); free(IMPRONTE); free(ELENCO); IMPRONTE = ELENCO = NULL; pthread_mutex_unlock(&N); }
