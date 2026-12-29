/* Un cliente HTTPS piccolo, sopra Mbed TLS. Il certificato si controlla sempre: non c'è modo di saltarlo. */
#include "rete.h"
#include <arpa/inet.h>
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <poll.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
#include <mbedtls/ctr_drbg.h>
#include <mbedtls/entropy.h>
#include <mbedtls/platform_util.h>
#include <mbedtls/ssl.h>
#include <psa/crypto.h>
#include "lettore.h"
#define ATTESA 30 /* secondi senza un byte: la rete è caduta */
#define RINVII 8
__asm__(".section .rodata\n.global rete_radici\n.hidden rete_radici\nrete_radici:\n.incbin \"" RADICI "\"\n.text\n");
extern const uint8_t rete_radici[];
#ifdef PC
const char *RETE_DEVIA, *RETE_RADICE;
#endif
struct Rete { int s, tls, chiudi, pezzi, finito; volatile int *basta; int64_t resta; mbedtls_ssl_context c; char b[16384]; size_t da, n; };
static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER; static int PRONTA; static mbedtls_x509_crt CA; static mbedtls_ssl_config CONF; static mbedtls_entropy_context EN; static mbedtls_ctr_drbg_context CASO;
int mbedtls_hardware_poll(void *x, unsigned char *o, size_t n, size_t *fatti) { (void)x; int f = open("/dev/urandom", O_RDONLY); size_t k = 0; while (f >= 0 && k < n) { ssize_t r = read(f, o + k, n - k); if (r < 0 && errno == EINTR) continue; if (r <= 0) break; k += (size_t)r; } if (f >= 0) close(f); *fatti = k; return k == n ? 0 : MBEDTLS_ERR_ENTROPY_SOURCE_FAILED; }
struct tm *mbedtls_platform_gmtime_r(const mbedtls_time_t *t, struct tm *o) { /* giorni e date senza passare dal fuso della console */
  int64_t s = (int64_t)*t, g = s / 86400, r = s % 86400; if (r < 0) r += 86400, g--;
  int64_t z = g + 719468, era = (z >= 0 ? z : z - 146096) / 146097, doe = z - era * 146097, yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365, doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153, m = mp < 10 ? mp + 3 : mp - 9;
  memset(o, 0, sizeof *o); o->tm_mday = (int)(doy - (153 * mp + 2) / 5 + 1); o->tm_mon = (int)m - 1; o->tm_year = (int)(yoe + era * 400 + (m <= 2) - 1900); o->tm_hour = (int)(r / 3600); o->tm_min = (int)(r / 60 % 60); o->tm_sec = (int)(r % 60); return o;
}
static int prepara(void) { /* una volta sola */
  pthread_mutex_lock(&M);
  if (!PRONTA) {
    int e = 0, n = 0; mbedtls_x509_crt_init(&CA); mbedtls_ssl_config_init(&CONF); mbedtls_entropy_init(&EN); mbedtls_ctr_drbg_init(&CASO);
    for (const uint8_t *p = rete_radici; ; ) { uint32_t l = p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; if (!l) break; if (!mbedtls_x509_crt_parse_der_nocopy(&CA, p + 4, l)) n++; p += 4 + l; }
#ifdef PC
    if (RETE_RADICE) { FILE *f = fopen(RETE_RADICE, "rb"); static uint8_t b[8192]; size_t k = f ? fread(b, 1, sizeof b - 1, f) : 0; if (f) fclose(f); if (mbedtls_x509_crt_parse(&CA, b, k + 1)) e = 1; }
#endif
    e = e || n < 100 || psa_crypto_init() != PSA_SUCCESS || mbedtls_ctr_drbg_seed(&CASO, mbedtls_entropy_func, &EN, (const unsigned char *)"plancia", 7) || mbedtls_ssl_config_defaults(&CONF, MBEDTLS_SSL_IS_CLIENT, MBEDTLS_SSL_TRANSPORT_STREAM, MBEDTLS_SSL_PRESET_DEFAULT);
    if (e) { mbedtls_ssl_config_free(&CONF); mbedtls_x509_crt_free(&CA); mbedtls_ctr_drbg_free(&CASO); mbedtls_entropy_free(&EN); }
    else { static const char *alpn[] = {"http/1.1", NULL}; mbedtls_ssl_conf_authmode(&CONF, MBEDTLS_SSL_VERIFY_REQUIRED); mbedtls_ssl_conf_ca_chain(&CONF, &CA, NULL); mbedtls_ssl_conf_rng(&CONF, mbedtls_ctr_drbg_random, &CASO); mbedtls_ssl_conf_alpn_protocols(&CONF, alpn); PRONTA = 1; }
  }
  int r = PRONTA; pthread_mutex_unlock(&M); return r;
}
void rete_fine(void) { pthread_mutex_lock(&M); if (PRONTA) { mbedtls_ssl_config_free(&CONF); mbedtls_x509_crt_free(&CA); mbedtls_ctr_drbg_free(&CASO); mbedtls_entropy_free(&EN); mbedtls_psa_crypto_free(); PRONTA = 0; } pthread_mutex_unlock(&M); }
/* aspetta che si possa leggere o scrivere, guardando ogni mezzo secondo se bisogna smettere */
static int aspetta(Rete *x, int cosa, int secondi) { for (int i = 0; i < secondi * 2; i++) { if (x->basta && *x->basta) return -1; struct pollfd p = {x->s, (short)cosa, 0}; int k = poll(&p, 1, 500); if (k > 0) return 0; if (k < 0 && errno != EINTR) return -1; } return -1; }
static int esce(void *v, const unsigned char *b, size_t n) { Rete *x = v; for (;;) { ssize_t k = send(x->s, b, n, MSG_NOSIGNAL); if (k >= 0) return (int)k; if (errno == EINTR) continue; if ((errno != EAGAIN && errno != EWOULDBLOCK) || aspetta(x, POLLOUT, ATTESA)) return MBEDTLS_ERR_SSL_INTERNAL_ERROR; } }
static int entra(void *v, unsigned char *b, size_t n) { Rete *x = v; for (;;) { ssize_t k = recv(x->s, b, n, 0); if (k >= 0) return (int)k; if (errno == EINTR) continue; if ((errno != EAGAIN && errno != EWOULDBLOCK) || aspetta(x, POLLIN, ATTESA)) return MBEDTLS_ERR_SSL_INTERNAL_ERROR; } }
/* https://sito[:443]/via: niente nome utente, niente porte strane, niente indirizzi numerici (la rete di casa resta fuori) */
static const char *smonta(const char *u, char *sito, size_t ns, char *via, size_t nv) {
  if (strncasecmp(u, "https://", 8)) return !strncasecmp(u, "http://", 7) ? "insicuro" : "indirizzo";
  u += 8; size_t l = strcspn(u, "/?#"), h = strcspn(u, ":/?#"), v = strcspn(u + l, "#"); if (!h || h >= ns || h > 253) return "indirizzo";
  if (h < l && (l - h != 4 || memcmp(u + h, ":443", 4))) return "indirizzo";
  int lettere = 0, punti = 0; for (size_t i = 0; i < h; i++) { unsigned char c = (unsigned char)u[i]; if (!isalnum(c) && c != '-' && c != '.') return "indirizzo"; if (c == '.') punti++, lettere = 0; else lettere |= isalpha(c) != 0; sito[i] = (char)tolower(c); }
  sito[h] = 0; if (!punti || !lettere || sito[0] == '.' || sito[h - 1] == '.') return "indirizzo";
  if (v + 2 > nv) return "indirizzo";
  size_t k = 0; if (u[l] != '/') via[k++] = '/'; for (size_t i = 0; i < v; i++) { unsigned char c = (unsigned char)u[l + i]; if (c <= 32 || c == 127) return "indirizzo"; via[k++] = (char)c; } via[k] = 0; return NULL;
}
const char *rete_url(const char *u) { char s[256], v[4096]; return smonta(u, s, sizeof s, v, sizeof v); }
static const char *collega(Rete *x, const char *sito) {
  struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_port = htons(443); int trovato = 0;
#ifdef PC
  if (RETE_DEVIA) { char b[64]; snprintf(b, sizeof b, "%s", RETE_DEVIA); char *p = strchr(b, ':'); if (p) *p++ = 0; a.sin_port = htons((uint16_t)(p ? atoi(p) : 443)); trovato = inet_pton(AF_INET, b, &a.sin_addr) == 1; }
#endif
  if (!trovato) {
    struct addrinfo g = {0}, *l = NULL; g.ai_family = AF_INET; g.ai_socktype = SOCK_STREAM; if (getaddrinfo(sito, NULL, &g, &l) || !l) return "sito_ignoto";
    a.sin_addr = ((struct sockaddr_in *)(void *)l->ai_addr)->sin_addr; freeaddrinfo(l);
    uint32_t i = ntohl(a.sin_addr.s_addr); if (i >> 24 == 127 || i >> 24 == 10 || i >> 24 == 0 || i >> 20 == 0xac1 || i >> 16 == 0xc0a8 || i >> 16 == 0xa9fe || i >> 28 >= 14) return "sito_ignoto"; /* un nome che porta nella rete di casa, o bloccato da chi filtra i nomi */
  }
  if ((x->s = socket(AF_INET, SOCK_STREAM, 0)) < 0) return "rete";
  int f = fcntl(x->s, F_GETFL, 0); if (f < 0 || fcntl(x->s, F_SETFL, f | O_NONBLOCK) < 0) return "rete";
  if (connect(x->s, (struct sockaddr *)&a, sizeof a)) { int g = 0; socklen_t gl = sizeof g; if (errno != EINPROGRESS || aspetta(x, POLLOUT, 15) || getsockopt(x->s, SOL_SOCKET, SO_ERROR, &g, &gl) || g) return "non_risponde"; }
  mbedtls_ssl_init(&x->c); x->tls = 1; if (mbedtls_ssl_setup(&x->c, &CONF) || mbedtls_ssl_set_hostname(&x->c, sito)) return "memoria"; mbedtls_ssl_set_bio(&x->c, x, esce, entra, NULL);
  int e; while ((e = mbedtls_ssl_handshake(&x->c)) == MBEDTLS_ERR_SSL_WANT_READ || e == MBEDTLS_ERR_SSL_WANT_WRITE) { }
  if (e) { uint32_t v = mbedtls_ssl_get_verify_result(&x->c); return e != MBEDTLS_ERR_X509_CERT_VERIFY_FAILED ? "non_risponde" : v & (MBEDTLS_X509_BADCERT_EXPIRED | MBEDTLS_X509_BADCERT_FUTURE) ? "scaduto" : "certificato"; }
  return NULL;
}
static long grezzo(Rete *x, void *b, size_t n) { /* i byte già arrivati, o altri. 0 = l'altro ha chiuso */
  if (x->da < x->n) { size_t k = x->n - x->da < n ? x->n - x->da : n; memcpy(b, x->b + x->da, k); x->da += k; return (long)k; }
  for (;;) { int k = mbedtls_ssl_read(&x->c, b, n); if (k >= 0) return k; if (k == MBEDTLS_ERR_SSL_PEER_CLOSE_NOTIFY) return 0; if (k != MBEDTLS_ERR_SSL_WANT_READ && k != MBEDTLS_ERR_SSL_WANT_WRITE && k != MBEDTLS_ERR_SSL_RECEIVED_NEW_SESSION_TICKET) return -1; if (x->basta && *x->basta) return -1; }
}
static int riga(Rete *x, char *o, size_t m) { size_t n = 0; for (;;) { char c; if (grezzo(x, &c, 1) != 1) return -1; if (c == '\n') break; if (n + 1 >= m) return -1; o[n++] = c; } if (n && o[n - 1] == '\r') n--; o[n] = 0; return (int)n; }
void rete_chiudi(Rete *x) { if (!x) return; if (x->tls) { if (!x->basta || !*x->basta) mbedtls_ssl_close_notify(&x->c); mbedtls_ssl_free(&x->c); } if (x->s >= 0) close(x->s); free(x); }
static int esa(int c) { return c >= '0' && c <= '9' ? c - '0' : (c | 32) >= 'a' && (c | 32) <= 'f' ? (c | 32) - 'a' + 10 : -1; }
static void sciogli(char *o, size_t m, const char *p, size_t n) { size_t k = 0; for (size_t i = 0; i < n && k + 1 < m; i++) { int a, b; if (p[i] == '%' && i + 2 < n && (a = esa(p[i + 1])) >= 0 && (b = esa(p[i + 2])) >= 0) { o[k++] = (char)(a * 16 + b); i += 2; } else o[k++] = p[i]; } o[k] = 0; if (strlen(o) != k) o[0] = 0; }
static void nome_da(const char *d, char *o, size_t m) { /* Content-Disposition: filename*=UTF-8''..., se no filename="..." */
  const char *p = strcasestr(d, "filename*=UTF-8''"); if (p) { p += 17; sciogli(o, m, p, strcspn(p, "; ")); if (o[0]) return; }
  if ((p = strcasestr(d, "filename="))) { p += 9; if (*p == '"') { size_t k = 0; for (p++; *p && *p != '"' && k + 1 < m; p++) { if (*p == '\\' && p[1]) p++; o[k++] = *p; } o[k] = 0; } else snprintf(o, m, "%.*s", (int)strcspn(p, "; "), p); }
}
Rete *rete_apri(const char *url, int64_t da, const char *segno, volatile int *basta, Risposta *r, const char **e) {
  char u[4096], sito[256], via[4096], l[8192], dove[4096]; memset(r, 0, sizeof *r); r->lungo = r->tutto = -1; *e = NULL;
  if (snprintf(u, sizeof u, "%s", url) >= (int)sizeof u) { *e = "indirizzo"; return NULL; }
  if ((*e = rete_url(u))) return NULL;
  if (!prepara()) { *e = "memoria"; return NULL; }
  for (int giro = 0; giro <= RINVII; giro++) {
    if ((*e = smonta(u, sito, sizeof sito, via, sizeof via))) return NULL;
    Rete *x = calloc(1, sizeof *x); if (!x) { *e = "memoria"; return NULL; } x->s = -1; x->basta = basta; x->resta = -1;
    char q[5200], ri[260] = ""; if (da > 0 && segno && segno[0]) snprintf(ri, sizeof ri, "Range: bytes=%lld-\r\nIf-Range: %s\r\n", (long long)da, segno);
    int k = snprintf(q, sizeof q, "GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: Plancia/" VERSIONE "\r\nAccept: */*\r\nAccept-Encoding: identity\r\n%sConnection: close\r\n\r\n", via, sito, ri), f = 0;
    if (!(*e = collega(x, sito))) while (f < k) { int w = mbedtls_ssl_write(&x->c, (unsigned char *)q + f, (size_t)(k - f)); if (w > 0) f += w; else if (w != MBEDTLS_ERR_SSL_WANT_READ && w != MBEDTLS_ERR_SSL_WANT_WRITE) { *e = "rete"; break; } }
    int mag, min; if (!*e && (riga(x, l, sizeof l) < 0 || sscanf(l, "HTTP/%d.%d %d", &mag, &min, &r->stato) != 3)) *e = "rete";
    if (*e) { if (basta && *basta) *e = "fermato"; rete_chiudi(x); return NULL; }
    r->lungo = r->tutto = -1; r->da = 0; r->pagina = 0; r->segno[0] = r->nome[0] = dove[0] = 0; char quando[80] = ""; int strano = 0; snprintf(r->sito, sizeof r->sito, "%s", sito);
    for (int i = 0; ; i++) {
      int n = riga(x, l, sizeof l); if (n < 0 || i > 200) { *e = "rete"; break; } if (!n) break;
      char *v = strchr(l, ':'); if (!v) continue; *v++ = 0; while (*v == ' ' || *v == '\t') v++;
      if (!strcasecmp(l, "Content-Length")) { char *g; errno = 0; long long z = strtoll(v, &g, 10); if (g != v && !errno && z >= 0) x->resta = z; }
      else if (!strcasecmp(l, "Transfer-Encoding")) x->pezzi = strcasestr(v, "chunked") != NULL;
      else if (!strcasecmp(l, "Content-Encoding")) strano = strcasecmp(v, "identity") != 0;
      else if (!strcasecmp(l, "Content-Range")) { long long a, b, t; if (sscanf(v, "bytes %lld-%lld/%lld", &a, &b, &t) == 3) r->da = a, r->tutto = t; }
      else if (!strcasecmp(l, "ETag")) { if (v[0] == '"' && strlen(v) < sizeof r->segno) strcpy(r->segno, v); }
      else if (!strcasecmp(l, "Last-Modified")) snprintf(quando, sizeof quando, "%.70s", v);
      else if (!strcasecmp(l, "Content-Disposition")) nome_da(v, r->nome, sizeof r->nome);
      else if (!strcasecmp(l, "Content-Type")) r->pagina = !strncasecmp(v, "text/html", 9);
      else if (!strcasecmp(l, "Location")) snprintf(dove, sizeof dove, "%s", v);
    }
    if (!*e && r->stato >= 300 && r->stato < 400 && dove[0]) {
      rete_chiudi(x);
      int n; if (!strncmp(dove, "//", 2)) n = snprintf(u, sizeof u, "https:%s", dove); else if (dove[0] == '/') n = snprintf(u, sizeof u, "https://%s%s", sito, dove); else if (strstr(dove, "://")) n = snprintf(u, sizeof u, "%s", dove); else { via[strcspn(via, "?")] = 0; char *t = strrchr(via, '/'); if (t) t[1] = 0; n = snprintf(u, sizeof u, "https://%s%s%s", sito, via, dove); }
      if (n < 0 || n >= (int)sizeof u) { *e = "indirizzo"; return NULL; }
      continue;
    }
    if (!*e && r->stato != 200 && r->stato != 206) *e = r->stato == 404 || r->stato == 410 ? "non_trovato" : r->stato == 416 ? "cambiato" : r->stato == 429 || r->stato == 503 ? "troppe_richieste" : r->stato == 401 || r->stato == 403 ? "vietato" : "sito";
    if (!*e && (strano || (r->stato == 206 && (r->da != da || da <= 0)))) *e = "sito";
    if (*e) { if (basta && *basta) *e = "fermato"; rete_chiudi(x); return NULL; }
    if (x->pezzi) x->resta = 0; else r->lungo = x->resta;
    if (r->stato == 200) r->tutto = r->lungo;
    if (!r->segno[0]) snprintf(r->segno, sizeof r->segno, "%s", quando);
    if (r->nome[0]) r->pagina = 0; /* con un nome suo è un file da salvare, qualunque cosa sia */
    if (!r->nome[0]) { const char *p = strchr(url + 8, '/'); size_t n = p ? strcspn(p, "?#") : 0; size_t j = n; while (j && p[j - 1] != '/') j--; if (n > j) sciogli(r->nome, sizeof r->nome, p + j, n - j); }
    return x;
  }
  *e = "rinvii"; return NULL;
}
long rete_leggi(Rete *x, void *b, size_t n) {
  if (x->finito || !n) return 0;
  if (x->pezzi) {
    if (!x->resta) { /* la lunghezza del prossimo pezzo; dopo il primo c'è una riga vuota da saltare */
      char l[1024], *f; if (x->chiudi && riga(x, l, sizeof l)) return -1;
      x->chiudi = 1; if (riga(x, l, sizeof l) < 1) return -1; errno = 0; long long z = strtoll(l, &f, 16); if (f == l || errno || z < 0 || (*f && *f != ';' && *f != ' ')) return -1;
      if (!z) { for (int i = 0; i < 100; i++) { int k = riga(x, l, sizeof l); if (k < 0) return -1; if (!k) break; } x->finito = 1; return 0; }
      x->resta = z;
    }
  } else if (!x->resta) { x->finito = 1; return 0; }
  if (x->resta >= 0 && (int64_t)n > x->resta) n = (size_t)x->resta;
  if (x->basta && *x->basta) return -1;
  long k = grezzo(x, b, n); if (k < 0) return -1; if (!k) { if (x->resta >= 0) return -1; x->finito = 1; return 0; }
  if (x->resta >= 0) x->resta -= k;
  return k;
}
