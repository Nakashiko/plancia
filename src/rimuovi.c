/* Rimuovere un gioco o un'app. Plancia non cancella file da sé: lo chiede a ShadowMountPlus (API locale, porta 10101), che sa se è un pacchetto o una cartella,
   rifiuta quello aperto e usa la disinstallazione della PS5. Per una cartella prima si elimina l'origine e poi si disinstalla: al contrario la rimetterebbe lui.
   Serve sempre una seconda conferma con un codice: sulla TV lo mette la pagina, da fuori va letto sulla TV. */
#include "lettore.h"
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
int SM_PORTA = 10101;
enum { NIENTE, CHIESTA, ELIMINO, DISINSTALLO, CONTROLLO, FATTA, FALLITA };
static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER;
static struct { char id[10], nome[200], codice[8], errore[48]; int fase, sbagli, cartella; time_t scade, fermo; int64_t liberati; } R;
/* una domanda a un programma della console (ShadowMountPlus, Payload Manager): il codice HTTP e la risposta; -1 = non risponde. Con un file al posto del corpo, lo consegna */
static int manda_file(int s, int f, int64_t b) { char q[1 << 16]; for (int64_t da = 0; da < b;) { ssize_t k = pread(f, q, sizeof q, (off_t)da); if (k <= 0) return -1; for (ssize_t i = 0; i < k;) { ssize_t x = send(s, q + i, (size_t)(k - i), MSG_NOSIGNAL); if (x <= 0) return -1; i += x; } da += k; } return 0; }
static int chiama(int porta, const char *verbo, const char *via, const char *extra, const char *corpo, int f, int64_t b, char **o, size_t *n, int secondi) {
  *o = NULL; *n = 0; int s = socket(AF_INET, SOCK_STREAM, 0); if (s < 0) return -1;
  struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_port = htons((uint16_t)porta); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  struct timeval w = {secondi, 0}; setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &w, sizeof w); setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &w, sizeof w);
  char q[4400]; int k = snprintf(q, sizeof q, "%s %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n%sContent-Length: %lld\r\nConnection: close\r\n\r\n%s", verbo, via, porta, extra, f < 0 ? (long long)strlen(corpo) : (long long)b, corpo);
  Testo t = {0}; int r = -1; time_t fine = time(NULL) + secondi;
  if (k > 0 && k < (int)sizeof q && !connect(s, (struct sockaddr *)&a, sizeof a) && send(s, q, (size_t)k, MSG_NOSIGNAL) == k && (f < 0 || !manda_file(s, f, b))) {
    char b[4096]; ssize_t x; while (t.n < 4u << 20 && time(NULL) <= fine && (x = recv(s, b, sizeof b, 0)) > 0) t_piu(&t, b, (size_t)x);
    char *c = !t.rotto && t.s ? strstr(t.s, "\r\n\r\n") : NULL;
    if (c && sscanf(t.s, "HTTP/1.%*c %d", &r) == 1) { c += 4; *n = t.n - (size_t)(c - t.s); if ((*o = malloc(*n + 1))) { memcpy(*o, c, *n); (*o)[*n] = 0; } else r = -1; } else r = -1;
  }
  free(t.s); close(s); return r;
}
int domanda(int porta, const char *verbo, const char *via, const char *extra, const char *corpo, char **o, size_t *n, int secondi) { return chiama(porta, verbo, via, extra, corpo, -1, 0, o, n, secondi); }
int consegna_file(int porta, const char *via, const char *extra, int f, int64_t b, int secondi) { char *o; size_t n; int h = chiama(porta, "POST", via, extra, "", f, b, &o, &n, secondi); free(o); return h; }
static int sm(const char *via, const char *corpo, char **o, size_t *n, int secondi) { char u[400]; snprintf(u, sizeof u, "/api/v1/%s", via); return chiama(SM_PORTA, "POST", u, "Content-Type: application/json\r\n", corpo, -1, 0, o, n, secondi); }
static int campo(const char *b, size_t n, const char *k, char *o, size_t m) { o[0] = 0; return b && json_prendi(b, n, (const char *const[]){k, NULL}, o, m); }
static int vero(const char *b, size_t n, const char *k) { char x[8]; return campo(b, n, k, x, sizeof x) && !strcmp(x, "true"); }
/* quanti titoli usano la stessa origine, o ne hanno una dentro quella: eliminarla per uno la toglierebbe a tutti */
static int stessa_origine(const char *lista, const char *percorso) {
  int n = 0; size_t l = strlen(percorso); char q[1024];
  for (const char *p = lista; l && (p = strstr(p, "\"path\""));) {
    p += 6; p += strspn(p, " \t\r\n:"); if (*p != '"') continue;
    if (json_prendi(p, strlen(p), (const char *const[]){NULL}, q, sizeof q)) n += !strncmp(q, percorso, l) && (!q[l] || q[l] == '/');
  }
  return n;
}
static int dice(Testo *o, int stato, const char *errore) { t_f(o, "{\"errore\":\"%s\"}", errore); return stato; }
int nuovo_codice(char o[8]) { uint32_t x = 0; int f = open("/dev/urandom", O_RDONLY), e = f < 0 || read(f, &x, sizeof x) != (ssize_t)sizeof x; if (f >= 0) close(f); snprintf(o, 8, "%06u", (unsigned)(x % 1000000u)); return e; }
int rimuovi_attiva(void) { pthread_mutex_lock(&M); int r = R.fase >= ELIMINO && R.fase <= CONTROLLO; pthread_mutex_unlock(&M); return r; }
int rimuovi_chiedi(const char *id, int sulla_tv, Testo *o) { /* lo stato HTTP; in o quello che serve per la conferma */
  if (rimuovi_attiva() || file_attivo()) return dice(o, 409, "occupato");
  pthread_mutex_lock(&M); int fermo = time(NULL) < R.fermo; pthread_mutex_unlock(&M); if (fermo) return dice(o, 429, "troppi");
  if (!strncmp(id, "PLNC", 4) || !strncmp(id, "PLDM", 4)) return dice(o, 403, "protetto");
  char q[64], *b, *l = NULL, p[1024], nome[200], x[24], codice[8]; size_t n, ln; snprintf(q, sizeof q, "{\"title_id\":\"%s\"}", id);
  int h = sm("games/info", q, &b, &n, 40); if (h != 200) { free(b); return h < 0 ? dice(o, 503, "shadowmount") : dice(o, 403, "protetto"); }
  int cartella = vero(b, n, "managed"), si = vero(b, n, "can_uninstall") && (cartella ? vero(b, n, "can_manage_source") : vero(b, n, "installed_pkg")), c_e = !cartella || vero(b, n, "source_available");
  int64_t salvati = campo(b, n, "save_data_size_status", x, sizeof x) && !strcmp(x, "0") && campo(b, n, "save_data_size_bytes", x, sizeof x) ? strtoll(x, NULL, 10) : -1;
  campo(b, n, "title_name", nome, sizeof nome); if (!nome[0]) snprintf(nome, sizeof nome, "%s", id);
  int via = campo(b, n, "path", p, sizeof p); free(b);
  if (!si) return dice(o, 403, "protetto");
  if (!c_e) return dice(o, 409, "assente");
  if (cartella) { h = via ? sm("games", "{}", &l, &ln, 20) : -1; int k = h == 200 && l ? stessa_origine(l, p) : 0; free(l); if (k != 1) return dice(o, 409, k > 1 ? "condiviso" : "incerto"); }
  if (nuovo_codice(codice)) return dice(o, 500, "codice");
  pthread_mutex_lock(&M);
  if (R.fase >= ELIMINO && R.fase <= CONTROLLO) { pthread_mutex_unlock(&M); return dice(o, 409, "occupato"); }
  time_t f = R.fermo; memset(&R, 0, sizeof R); R.fermo = f; snprintf(R.id, sizeof R.id, "%.9s", id); memcpy(R.nome, nome, sizeof R.nome); memcpy(R.codice, codice, 8); R.cartella = cartella; R.fase = CHIESTA; R.scade = time(NULL) + 180;
  pthread_mutex_unlock(&M);
  t_f(o, "{\"id\":\"%s\",\"cartella\":%s,\"salvataggi\":%lld,\"codice\":", id, cartella ? "true" : "false", (long long)salvati); if (sulla_tv) t_f(o, "\"%s\"}", codice); else t_f(o, "null}");
  if (!sulla_tv) { char a[320]; snprintf(a, sizeof a, "Plancia: %s\n%.120s", codice, nome); notifica(a); }
  return 200;
}
static void segna(int fase, const char *errore) { pthread_mutex_lock(&M); R.fase = fase; snprintf(R.errore, sizeof R.errore, "%s", errore); pthread_mutex_unlock(&M); }
/* il motivo detto da ShadowMountPlus, solo se è una parola semplice */
static void motivo(const char *b, size_t n, const char *k, const char *se_no, char o[48]) { if (!campo(b, n, k, o, 48) || !o[0] || o[strspn(o, "abcdefghijklmnopqrstuvwxyz_0123456789")]) snprintf(o, 48, "%s", se_no); }
static void *lavora(void *z) {
  (void)z; char id[10], q[96], e[48], x[24], *b; size_t n; int cartella, h; pthread_mutex_lock(&M); memcpy(id, R.id, sizeof id); cartella = R.cartella; pthread_mutex_unlock(&M);
  int64_t prima = libero_ora();
  if (cartella) {
    snprintf(q, sizeof q, "{\"title_id\":\"%s\",\"confirm\":true}", id); h = sm("games/delete", q, &b, &n, 60);
    if (h != 202 && !(h == 200 && vero(b, n, "source_missing"))) { motivo(b, n, "error_reason", h < 0 ? "shadowmount" : "rifiuto", e); free(b); segna(FALLITA, e); return NULL; }
    if (h == 202) {
      if (!campo(b, n, "job_id", x, sizeof x) || x[strspn(x, "0123456789")]) snprintf(x, sizeof x, "0");
      free(b); snprintf(q, sizeof q, "{\"job_id\":%s}", x);
      for (int muto = 0;;) {
        sleep(1); h = sm("games/storage/status", q, &b, &n, 20);
        if (h != 200) { free(b); if (++muto < 15) continue; segna(FALLITA, "a_meta"); return NULL; }
        muto = 0; if (vero(b, n, "active")) { free(b); continue; }
        if (!campo(b, n, "result_status", x, sizeof x) || strcmp(x, "0")) { motivo(b, n, "result_error_reason", "a_meta", e); free(b); segna(FALLITA, e); return NULL; }
        free(b); break;
      }
    } else free(b);
    segna(DISINSTALLO, "");
  }
  snprintf(q, sizeof q, "{\"title_id\":\"%s\"}", id);
  for (int i = 0;; i++) { /* dopo un'eliminazione rilegge i suoi dischi: per un po' può rispondere che è occupato */
    if (cartella && !titolo_presente(id)) break;
    h = sm("games/uninstall", q, &b, &n, 60); if (h == 200) { free(b); break; }
    motivo(b, n, "error_reason", h < 0 ? "shadowmount" : "rifiuto", e); free(b);
    if (cartella ? i >= 30 : h != 409 || i >= 5 || !strcmp(e, "game_active")) { segna(FALLITA, cartella ? "resta_icona" : e); return NULL; }
    sleep(2);
  }
  segna(CONTROLLO, "");
  for (int i = 0; titolo_presente(id); i++) { if (i >= 180) { segna(FALLITA, cartella ? "resta_icona" : "ancora_li"); return NULL; } sleep(1); }
  char nome[200]; pthread_mutex_lock(&M); memcpy(nome, R.nome, sizeof nome); pthread_mutex_unlock(&M); ricorda_rimossa(id, nome);
  sleep(2); int64_t dopo = libero_ora(); pthread_mutex_lock(&M); R.liberati = dopo > prima ? dopo - prima : 0; R.fase = FATTA; pthread_mutex_unlock(&M); rileggi();
  return NULL;
}
int rimuovi_conferma(const char *id, const char *codice, Testo *o) {
  pthread_mutex_lock(&M); int e = 0;
  if (R.fase != CHIESTA || strcmp(R.id, id) || time(NULL) > R.scade) e = 410;
  else if (strcmp(R.codice, codice)) { e = 403; if (++R.sbagli >= 5) { R.fase = NIENTE; R.fermo = time(NULL) + 60; e = 429; } }
  else { R.fase = R.cartella ? ELIMINO : DISINSTALLO; memset(R.codice, 0, sizeof R.codice); }
  pthread_mutex_unlock(&M); if (e) return dice(o, e, e == 410 ? "scaduta" : e == 429 ? "troppi" : "sbagliato");
  pthread_t p; pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setstacksize(&a, 1 << 20); pthread_attr_setdetachstate(&a, PTHREAD_CREATE_DETACHED);
  if (pthread_create(&p, &a, lavora, NULL)) { segna(FALLITA, "memoria"); return dice(o, 500, "memoria"); }
  t_f(o, "{\"id\":\"%s\"}", id); return 202;
}
void rimuovi_json(Testo *o) {
  pthread_mutex_lock(&M); t_f(o, "{\"id\":\"%s\",\"fase\":%d,\"errore\":\"%s\",\"liberati\":%lld}", R.id, R.fase, R.errore, (long long)R.liberati); pthread_mutex_unlock(&M);
}
