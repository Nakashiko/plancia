/* Plancia, modulo per PS5. Copyright 2026. GPL-3.0-or-later (usa parti di ps5-payload-sdk).
   Serve una pagina e un JSON sulla rete di casa. Va su Internet solo per quello che si chiede da Scarica (prendi.c, rete.c) e, al massimo una volta al giorno e se non lo si spegne, per sapere se è uscita una Plancia nuova (nuova_servi). Scrive solo la sua icona (riquadro.c), la nota delle versioni dei giochi (diagnosi.c) e quello che si chiede da Spazio (rimuovi.c), da File (file.c) e da Scarica. */
#include "file.h"
#include "rete.h"
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <poll.h>
#include <netinet/in.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <unistd.h>
#include <zlib.h>
#define STBI_ONLY_PNG
#define STBI_NO_STDIO
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#define STBI_MAX_DIMENSIONS 8192
#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_STATIC
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#pragma GCC diagnostic ignored "-Wsign-compare"
#include "stb_image.h"
#pragma GCC diagnostic pop
#ifndef FONTE
#define FONTE ""                                           /* servizio versioni; vuoto = non collegato */
#endif
#define PORTA 9190
#ifdef PC
#define VIVO 2                                             /* ogni quanti secondi riguarda i programmi in funzione */
#else
#define VIVO 20
#endif
__attribute__((used, retain)) static const char DICHIARA[] = "plancia-version:" VERSIONE; /* così Plancia, e chi vuole, legge la versione dal file */
__asm__(".section .rodata\n.global pagina_dati\n.hidden pagina_dati\npagina_dati:\n.incbin \"" PAGINA "\"\n.global pagina_fine\n.hidden pagina_fine\npagina_fine:\n.byte 0\n.global tv_dati\n.hidden tv_dati\ntv_dati:\n.incbin \"" PAGINA_TV "\"\n.global tv_fine\n.hidden tv_fine\ntv_fine:\n.byte 0\n.text\n");
extern const char pagina_dati[], pagina_fine[], tv_dati[], tv_fine[]; extern const char riq_icona[], riq_fine[];
static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t C = PTHREAD_COND_INITIALIZER;
static Testo FOTO; static struct { char id[10], base[256]; int icona, sfondo; } *NOTI; static int NNOTI;
static volatile int BASTA, RILEGGI = 1; static volatile time_t CHIESTA; static char IP[64] = "127.0.0.1"; static int LONTANO; /* solo nelle prove: chi chiede non è la TV */
static void pubblica(const Console *c) {
  Testo t = {0}; console_json(c, &t); void *n = malloc(((size_t)c->n + 1) * sizeof *NOTI); if (t.rotto || !n) { free(t.s); free(n); return; }
  pthread_mutex_lock(&M); free(FOTO.s); FOTO = t; free(NOTI); NOTI = n; NNOTI = c->n;
  for (int i = 0; i < c->n; i++) { memcpy(NOTI[i].id, c->t[i].id, 10); memcpy(NOTI[i].base, c->t[i].pezzi[1], 256); NOTI[i].icona = c->t[i].icona; NOTI[i].sfondo = c->t[i].sfondo; }
  pthread_mutex_unlock(&M);
}
static void *lavora(void *x) {
  (void)x;
  static Console c;
  while (!BASTA) {
    int tutto; pthread_mutex_lock(&M);
    if (!RILEGGI && !BASTA) { struct timespec f; clock_gettime(CLOCK_REALTIME, &f); f.tv_sec += VIVO; pthread_cond_timedwait(&C, &M, &f); }
    tutto = RILEGGI; RILEGGI = 0; pthread_mutex_unlock(&M); if (BASTA) break;
    /* tra una lettura e l'altra guarda solo quello che cambia da solo, e solo se qualcuno ha la pagina aperta */
    if (!tutto) { if (c.t && time(NULL) - CHIESTA < 90) { leggi_porte(&c); int nuovo = leggi_vivo(&c); pubblica(&c); if (nuovo) RILEGGI = 1; } continue; }
    console_libera(&c); leggi_console(&c); if (!c.t) { sleep(2); RILEGGI = 1; continue; }
    versioni_ricorda(&c);
    snprintf(c.indirizzo, sizeof c.indirizzo, "%.31s", IP);
    c.misura = 1; pubblica(&c); leggi_programmi(&c); file_titoli(&c); leggi_vivo(&c); c.misura = c.n > 0; pubblica(&c);
    for (int i = 0; i < c.n && !BASTA; i++) { misura_titolo(&c, i, &BASTA); c.misura = i + 1 < c.n; pubblica(&c); }
  }
  console_libera(&c); return NULL;
}
void riguarda(void) { pthread_mutex_lock(&M); pthread_cond_signal(&C); pthread_mutex_unlock(&M); }
void rileggi(void) { pthread_mutex_lock(&M); RILEGGI = 1; pthread_cond_signal(&C); pthread_mutex_unlock(&M); }
/* --- immagini: gli sfondi sono 4K e le icone pesano mezzo mega; le spedisce ridotte. Tipi: s = sfondo a 960, v = velo a 320 per la TV, m = icona piccola, con la sua trasparenza --- */
static void pezzo(Testo *t, const char *tipo, const uint8_t *d, uint32_t n) { uint8_t b[4] = {n >> 24, n >> 16, n >> 8, n}; t_piu(t, b, 4); size_t da = t->n; t_piu(t, tipo, 4); if (n) t_piu(t, d, n); if (t->rotto) return; uint32_t k = (uint32_t)crc32(0, (const Bytef *)t->s + da, n + 4); uint8_t e[4] = {k >> 24, k >> 16, k >> 8, k}; t_piu(t, e, 4); }
static int riduci(const uint8_t *f, size_t n, Testo *o, int largo, int alfa) {
  int w, h, k; if (n > 40u << 20 || !stbi_info_from_memory(f, (int)n, &w, &h, &k) || (int64_t)w * h > 3840 * 2400) return -1;
  int K = alfa && (k == 2 || k == 4) ? 4 : 3; uint8_t *p = stbi_load_from_memory(f, (int)n, &w, &h, &k, K); if (!p) return -1;
  int r = (w + largo - 1) / largo, W = w / r, H = h / r; size_t riga = (size_t)W * (size_t)K + 1; uint8_t *q = W && H ? malloc(riga * (size_t)H) : NULL, *z = NULL; uLongf zn = q ? compressBound((uLong)(riga * (size_t)H)) : 0; int e = -1;
  if (q && (z = malloc(zn))) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
      uint32_t s[3] = {0}, a = 0; for (int j = 0; j < r; j++) for (int i = 0; i < r; i++) { const uint8_t *u = p + ((size_t)(y * r + j) * (size_t)w + (size_t)(x * r + i)) * (size_t)K; uint32_t g = K == 4 ? u[3] : 255; a += g; for (int c = 0; c < 3; c++) s[c] += u[c] * g; }
      uint8_t *u = q + (size_t)y * riga + 1 + (size_t)x * (size_t)K; for (int c = 0; c < 3; c++) u[c] = a ? (uint8_t)(s[c] / a) : 0; if (K == 4) u[3] = (uint8_t)(a / (uint32_t)(r * r));
    }
    for (int y = H - 1; y >= 0; y--) { uint8_t *a = q + (size_t)y * riga; a[0] = 1; for (size_t x = riga - 1; x > (size_t)K; x--) a[x] = (uint8_t)(a[x] - a[x - (size_t)K]); } /* filtro Sub */
    if (compress2(z, &zn, q, (uLong)(riga * (size_t)H), 5) == Z_OK) { uint8_t t[13] = {W >> 24, W >> 16, W >> 8, W, H >> 24, H >> 16, H >> 8, H, 8, K == 4 ? 6 : 2, 0, 0, 0}; t_piu(o, "\x89PNG\r\n\x1a\n", 8); pezzo(o, "IHDR", t, 13); pezzo(o, "IDAT", z, (uint32_t)zn); pezzo(o, "IEND", NULL, 0); e = o->rotto; }
  }
  free(z); free(q); stbi_image_free(p); return e;
}
#define POSTI 64
static struct { char id[12]; Testo t; unsigned uso; } CASSETTO[POSTI]; static unsigned ORA;
static pthread_mutex_t MI = PTHREAD_MUTEX_INITIALIZER; /* un'immagine alla volta: ognuna occupa decine di MB mentre si riduce */
static const Testo *ridotta(char tipo, const char *titolo, const char *base) {
  char id[12]; snprintf(id, sizeof id, "%c%s", tipo, titolo); int v = 0; for (int i = 0; i < POSTI; i++) { if (!strcmp(CASSETTO[i].id, id)) { CASSETTO[i].uso = ++ORA; return &CASSETTO[i].t; } if (CASSETTO[i].uso < CASSETTO[v].uso) v = i; }
  char p[320]; size_t n; snprintf(p, sizeof p, "%s%s", base, tipo == 'm' ? "icon0.png" : "pic0.png"); uint8_t *f = leggi_file(p, 40 << 20, &n); Testo t = {0}; if (!f || riduci(f, n, &t, tipo == 's' ? 960 : tipo == 'v' ? 320 : 192, tipo == 'm')) { free(f); free(t.s); return NULL; }
  free(f); free(CASSETTO[v].t.s); CASSETTO[v].t = t; strcpy(CASSETTO[v].id, id); CASSETTO[v].uso = ++ORA; return &CASSETTO[v].t;
}
/* --- server: fino a 12 connessioni insieme, così una lenta non ferma le altre --- */
static int APERTE; static pthread_mutex_t MA = PTHREAD_MUTEX_INITIALIZER;
static int conto(int d) { pthread_mutex_lock(&MA); int n = APERTE += d; pthread_mutex_unlock(&MA); return n; }
static int manda(int s, const char *p, size_t n) { while (n) { ssize_t k = send(s, p, n, MSG_NOSIGNAL); if (k < 0 && errno == EINTR) continue; if (k <= 0) return -1; p += k; n -= (size_t)k; } return 0; }
static void rispondi(int s, const char *stato, const char *tipo, const char *b, size_t n, int solo, int tieni) {
  char h[900]; int k = snprintf(h, sizeof h, "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %zu\r\nConnection: close\r\nCache-Control: %s\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nX-Frame-Options: DENY\r\nContent-Security-Policy: default-src 'none'; img-src 'self' data: https://prosperostore.net; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self' %s; base-uri 'none'; form-action 'none'\r\n\r\n", stato, tipo, n, tieni ? "private, max-age=600" : "no-store", FONTE);
  if (k > 0 && k < (int)sizeof h && !manda(s, h, (size_t)k) && !solo) manda(s, b, n);
}
static void no(int s, const char *stato) { rispondi(s, stato, "text/plain; charset=utf-8", stato, strlen(stato), 0, 0); }
static const char *testata(const char *r, const char *k) { size_t n = strlen(k); for (const char *p = strstr(r, "\r\n"); p && p[2] && p[2] != '\r'; p = strstr(p + 2, "\r\n")) if (!strncasecmp(p + 2, k, n) && p[2 + n] == ':') { p += 3 + n; while (*p == ' ') p++; return p; } return NULL; }
static void preso(const char *r, const char *k, char *o, size_t m) { const char *h = testata(r, k); snprintf(o, m, "%.*s", h ? (int)strcspn(h, "\r") : 0, h ? h : ""); } /* una riga della testata, copiata */
static int dalla_tv(int s) { struct sockaddr_in da = {0}; socklen_t l = sizeof da; return !LONTANO && !getpeername(s, (struct sockaddr *)&da, &l) && da.sin_addr.s_addr == htonl(INADDR_LOOPBACK); }
/* il corpo di una richiesta: al massimo 96 KB (200 nomi lunghi), l'inizio è già arrivato con la testata */
static char *corpo(int s, const char *r, size_t n) {
  const char *l = testata(r, "Content-Length"), *da = strstr(r, "\r\n\r\n") + 4; long m = l ? strtol(l, NULL, 10) : 0; if (m < 0 || m > 96 << 10) return NULL;
  char *b = calloc(1, (size_t)m + 1); size_t k = n - (size_t)(da - r); if (!b) return NULL; if (k > (size_t)m) k = (size_t)m; memcpy(b, da, k); time_t t0 = time(NULL);
  while (k < (size_t)m) { ssize_t x = recv(s, b + k, (size_t)m - k, 0); if (x <= 0 || time(NULL) - t0 > 5) { free(b); return NULL; } k += (size_t)x; }
  if (strlen(b) != (size_t)m) { free(b); return NULL; }
  return b;
}
static void servi(int s) {
  char r[4096]; size_t n = 0; struct timeval w = {4, 0}, scrivi = {15, 0}; setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &w, sizeof w); setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &scrivi, sizeof scrivi);
  time_t t0 = time(NULL); r[0] = 0;
  while (!strstr(r, "\r\n\r\n")) { if (n == sizeof r - 1) { no(s, "431 Request Header Fields Too Large"); return; } ssize_t k = recv(s, r + n, sizeof r - 1 - n, 0); if (k <= 0 || time(NULL) - t0 > 5) return; n += (size_t)k; r[n] = 0; }
  /* solo indirizzi numerici o localhost: una pagina esterna non può farsi passare per la console */
  const char *o = testata(r, "Host"); size_t ho = o ? strspn(o, "0123456789.") : 0; if (!o || !(ho || (!strncasecmp(o, "localhost", 9) && (ho = 9))) || !strchr(":\r", o[ho])) { no(s, "403 Use the numeric address"); return; }
  char m[8], v[128]; if (sscanf(r, "%7s %127s HTTP/1.", m, v) != 2) { no(s, "400 Bad Request"); return; }
  v[strcspn(v, "?")] = 0;
  if (!strcmp(m, "POST")) {
    if (!testata(r, "X-Plancia")) { no(s, "403 Forbidden"); return; }
    if (!strcmp(v, "/api/rileggi")) { pthread_mutex_lock(&M); RILEGGI = 1; pthread_cond_signal(&C); pthread_mutex_unlock(&M); no(s, "202 Accepted"); }
    else if (!strcmp(v, "/api/riquadro")) {
      int e = riquadro_crea(); char b[32]; snprintf(b, sizeof b, "{\"esito\":\"%x\"}", (unsigned)e); printf("riquadro: %x\n", (unsigned)e); fflush(stdout);
      pthread_mutex_lock(&M); RILEGGI = 1; pthread_cond_signal(&C); pthread_mutex_unlock(&M); rispondi(s, e ? "500 Internal Server Error" : "200 OK", "application/json; charset=utf-8", b, strlen(b), 0, 0);
    }
    else if (!strncmp(v, "/api/rimuovi/", 13)) { /* /api/rimuovi/<titolo> chiede, /api/rimuovi/<titolo>/<codice> conferma */
      char id[10] = "", cod[8] = ""; int k = 0, noto = 0; if (sscanf(v + 13, "%9[A-Z0-9]%n/%7[0-9]%n", id, &k, cod, &k) < 1 || v[13 + k]) { no(s, "404 Not Found"); return; }
      pthread_mutex_lock(&M); for (int i = 0; i < NNOTI; i++) noto |= !strcmp(NOTI[i].id, id); pthread_mutex_unlock(&M); if (!noto) { no(s, "404 Not Found"); return; }
      int tv = dalla_tv(s);
      Testo o = {0}; int h = cod[0] ? rimuovi_conferma(id, cod, &o) : rimuovi_chiedi(id, tv, &o); char st[24]; snprintf(st, sizeof st, "%d Plancia", h);
      if (o.rotto || !o.s) no(s, "500 Internal Server Error"); else rispondi(s, st, "application/json; charset=utf-8", o.s, o.n, 0, 0);
      free(o.s);
    }
    else if (!strcmp(v, "/api/file/pezzo")) { /* i byte di un file: non passano dalla memoria tutti insieme */
      char k[40], id[40], da[24], lu[24]; preso(r, "X-Chiave", k, sizeof k); preso(r, "X-Invio", id, sizeof id); preso(r, "X-Da", da, sizeof da); preso(r, "Content-Length", lu, sizeof lu); const char *b = strstr(r, "\r\n\r\n") + 4;
      Testo o = {0}; int e; if (!dalla_tv(s) && !file_chiave(k)) { t_f(&o, "{\"errore\":\"chiave\"}"); e = 401; } else e = scambio_pezzo(s, id, da[0] ? strtoll(da, NULL, 10) : -1, strtoll(lu, NULL, 10), b, n - (size_t)(b - r), &o);
      char st[24]; snprintf(st, sizeof st, "%d Plancia", e); if (o.rotto || !o.s) no(s, "500 Internal Server Error"); else rispondi(s, st, "application/json; charset=utf-8", o.s, o.n, 0, 0);
      free(o.s);
    }
    else if (!strcmp(v, "/api/file/immagine")) { /* da guardare nella pagina: i byte, non un JSON */
      char *b = corpo(s, r, n), k[40]; if (!b) { no(s, "400 Bad Request"); return; } preso(r, "X-Chiave", k, sizeof k);
      Testo o = {0}; const char *tipo; int e = guarda_immagine(b, k, dalla_tv(s), &o, &tipo); char st[24]; snprintf(st, sizeof st, "%d Plancia", e); free(b);
      if (o.rotto || !o.s) no(s, "500 Internal Server Error"); else rispondi(s, st, tipo ? tipo : "application/json; charset=utf-8", o.s, o.n, 0, 0);
      free(o.s);
    }
    else if (!strncmp(v, "/api/file/", 10)) {
      char *b = corpo(s, r, n), k[40] = ""; if (!b) { no(s, "400 Bad Request"); return; } const char *h = testata(r, "X-Chiave"); if (h) snprintf(k, sizeof k, "%.*s", (int)strcspn(h, "\r"), h);
      Testo o = {0}; int e = file_servi(v + 10, b, k, dalla_tv(s), &o); char st[24]; snprintf(st, sizeof st, "%d Plancia", e); free(b);
      if (o.rotto || !o.s) no(s, "500 Internal Server Error"); else rispondi(s, st, "application/json; charset=utf-8", o.s, o.n, 0, 0);
      free(o.s);
    }
    else if (!strcmp(v, "/api/nuova")) {
      char *b = corpo(s, r, n), k[40]; if (!b) { no(s, "400 Bad Request"); return; } preso(r, "X-Chiave", k, sizeof k); Testo o = {0}; int e = nuova_servi(b, dalla_tv(s) || file_chiave(k), &o); char st[24]; snprintf(st, sizeof st, "%d Plancia", e); free(b);
      if (o.rotto || !o.s) no(s, "500 Internal Server Error"); else rispondi(s, st, "application/json; charset=utf-8", o.s, o.n, 0, 0);
      free(o.s);
    }
    else if (!strcmp(v, "/api/chiudi")) { no(s, "200 OK"); BASTA = 1; }
    else no(s, "404 Not Found");
    return;
  }
  int solo = !strcmp(m, "HEAD"); if (!solo && strcmp(m, "GET")) { no(s, "405 Method Not Allowed"); return; }
  if (!strcmp(v, "/")) {
    struct sockaddr_in da = {0}; socklen_t l = sizeof da; if (!getpeername(s, (struct sockaddr *)&da, &l) && da.sin_addr.s_addr == htonl(INADDR_LOOPBACK)) { printf("aperta sulla console\n"); fflush(stdout); }
    /* il browser della PS5 ha una pagina sua: più grande e coi tasti del controller */
    const char *ua = testata(r, "User-Agent"); size_t ul = ua ? strcspn(ua, "\r") : 0; int tele = 0; for (size_t i = 0; i + 13 <= ul && !tele; i++) tele = !memcmp(ua + i, "PlayStation 5", 13);
    if (tele) rispondi(s, "200 OK", "text/html; charset=utf-8", tv_dati, (size_t)(tv_fine - tv_dati), solo, 0); else rispondi(s, "200 OK", "text/html; charset=utf-8", pagina_dati, (size_t)(pagina_fine - pagina_dati), solo, 0);
    return; }
  if (!strncmp(v, "/scarica/", 9)) { char ra[64], se[64]; preso(r, "Range", ra, sizeof ra); preso(r, "If-Range", se, sizeof se); const char *e = scambio_manda(s, v + 9, ra[0] ? ra : NULL, se[0] ? se : NULL, solo); if (e) no(s, e); return; }
  if (!strcmp(v, "/favicon.ico")) { rispondi(s, "200 OK", "image/png", riq_icona, (size_t)(riq_fine - riq_icona), solo, 1); return; }
  if (!strcmp(v, "/api/rimozione")) { Testo o = {0}; rimuovi_json(&o); if (o.rotto || !o.s) no(s, "500 Internal Server Error"); else rispondi(s, "200 OK", "application/json; charset=utf-8", o.s, o.n, solo, 0); free(o.s); return; }
  if (!strcmp(v, "/api/console")) { CHIESTA = time(NULL); pthread_mutex_lock(&M); char *b = FOTO.s ? strdup(FOTO.s) : NULL; pthread_mutex_unlock(&M); if (b) rispondi(s, "200 OK", "application/json; charset=utf-8", b, strlen(b), solo, 0); else no(s, "503 Service Unavailable"); free(b); return; }
  char ti = !strncmp(v, "/sfondo/", 8) ? 's' : !strncmp(v, "/velo/", 6) ? 'v' : !strncmp(v, "/mini/", 6) ? 'm' : 0; int ic = !strncmp(v, "/icona/", 7); const char *cod = strchr(v + 1, '/'); char base[256] = "", id[10] = "";
  if ((ic || ti) && cod) { pthread_mutex_lock(&M); for (int i = 0; i < NNOTI; i++) if (!strcmp(NOTI[i].id, cod + 1) && (ic || ti == 'm' ? NOTI[i].icona : NOTI[i].sfondo)) { memcpy(id, NOTI[i].id, 10); memcpy(base, NOTI[i].base, 256); } pthread_mutex_unlock(&M); }
  if (ic && *id) { char p[320]; size_t k; snprintf(p, sizeof p, "%sicon0.png", base); uint8_t *b = leggi_file(p, 8 << 20, &k); if (b) { rispondi(s, "200 OK", "image/png", (char *)b, k, solo, 1); free(b); return; } }
  if (ti && *id) { char *b = NULL; size_t k = 0; pthread_mutex_lock(&MI); const Testo *t = BASTA ? NULL : ridotta(ti, id, base); if (t && (b = malloc(t->n))) memcpy(b, t->s, k = t->n); pthread_mutex_unlock(&MI); if (b) { rispondi(s, "200 OK", "image/png", b, k, solo, 1); free(b); return; } }
  no(s, "404 Not Found");
}
/* quello che si vede sulla TV: l'icona al primo avvio, poi la pagina. In un filo a parte: se la console non risponde, Plancia funziona lo stesso */
static void *tv(void *x) {
  int e = riquadro_prima_volta(); printf("icona: %x\n", (unsigned)e); fflush(stdout); if (!e) { pthread_mutex_lock(&M); RILEGGI = 1; pthread_cond_signal(&C); pthread_mutex_unlock(&M); }
  e = pagina_apri((int)(intptr_t)x); printf("pagina: %x\n", (unsigned)e); fflush(stdout); return NULL;
}
static void *ospite(void *x) { int s = (int)(intptr_t)x; servi(s); shutdown(s, SHUT_WR); close(s); conto(-1); return NULL; }
static void indirizzo(char *o, size_t m) {
  struct ifaddrs *a, *i; snprintf(o, m, "127.0.0.1"); if (getifaddrs(&a)) return;
  for (i = a; i; i = i->ifa_next) if (i->ifa_addr && i->ifa_addr->sa_family == AF_INET && !(i->ifa_flags & IFF_LOOPBACK)) { const uint8_t *x = (const uint8_t *)&((struct sockaddr_in *)(void *)i->ifa_addr)->sin_addr; if (x[0]) { snprintf(o, m, "%u.%u.%u.%u", x[0], x[1], x[2], x[3]); break; } }
  freeifaddrs(a);
}
#ifndef PC
typedef struct { char x[45], testo[3075]; } Avviso; int sceKernelSendNotificationRequest(int, Avviso *, size_t, int);
#endif
void notifica(const char *t) { /* sulla console non finisce nel registro, che si legge anche da fuori: può contenere un codice */
#ifdef PC
  printf("avviso: %s\n", t); fflush(stdout);
#else
  Avviso *n = calloc(1, sizeof *n); if (!n) return; snprintf(n->testo, sizeof n->testo, "%s", t); sceKernelSendNotificationRequest(0, n, sizeof *n, 0); free(n);
#endif
}
static void avvisa(const char *f, const char *a) {
  char b[256]; snprintf(b, sizeof b, f, a, PORTA); printf("%s\n", b); fflush(stdout);
#ifndef PC
  notifica(b);
#endif
}
static int ascolta(int porta) {
  int s = socket(AF_INET, SOCK_STREAM, 0), si = 1; if (s < 0) return -1; setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &si, sizeof si);
  struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_port = htons((uint16_t)porta); a.sin_addr.s_addr = htonl(INADDR_ANY);
  if (bind(s, (struct sockaddr *)&a, sizeof a) || listen(s, 16)) { close(s); return -1; }
  return s;
}
/* se un'altra Plancia è già accesa le chiede di chiudersi, così la nuova prende il suo posto */
static void sostituisci(int porta) {
  int s = socket(AF_INET, SOCK_STREAM, 0); if (s < 0) return; struct sockaddr_in a = {0}; a.sin_family = AF_INET; a.sin_port = htons((uint16_t)porta); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); struct timeval w = {3, 0}; setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &w, sizeof w);
  if (!connect(s, (struct sockaddr *)&a, sizeof a)) { static const char q[] = "POST /api/chiudi HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Plancia: 1\r\n\r\n"; char b[256]; if (!manda(s, q, sizeof q - 1)) while (recv(s, b, sizeof b, 0) > 0) {} }
  close(s);
}
#ifdef PC
extern int64_t FINTO_LIBERO, FINTO_TOTALE; extern uint32_t FINTO_FW;
#endif
int main(int n, char **v) {
#ifdef PC
  int SULLA_TV = 0;
#else
  enum { SULLA_TV = 1 };
#endif
  int porta = PORTA; (void)n; (void)v; signal(SIGPIPE, SIG_IGN); NATO = (int64_t)time(NULL);
#ifdef PC
  for (int i = 1; i + 1 < n; i += 2) { if (!strcmp(v[i], "--radice")) snprintf(RADICE, sizeof RADICE, "%s", v[i + 1]); else if (!strcmp(v[i], "--porta")) porta = atoi(v[i + 1]); else if (!strcmp(v[i], "--sm")) SM_PORTA = atoi(v[i + 1]); else if (!strcmp(v[i], "--pm")) PM_PORTA = atoi(v[i + 1]); else if (!strcmp(v[i], "--devia")) RETE_DEVIA = v[i + 1]; else if (!strcmp(v[i], "--negozio-chiave")) NEGOZIO_CHIAVE = v[i + 1]; else if (!strcmp(v[i], "--radice-rete")) RETE_RADICE = v[i + 1]; else if (!strcmp(v[i], "--lontano")) LONTANO = atoi(v[i + 1]); else if (!strcmp(v[i], "--tv")) SULLA_TV = atoi(v[i + 1]); else if (!strcmp(v[i], "--libero")) FINTO_LIBERO = atoll(v[i + 1]); else if (!strcmp(v[i], "--totale")) FINTO_TOTALE = atoll(v[i + 1]); else if (!strcmp(v[i], "--fw")) FINTO_FW = (uint32_t)strtoul(v[i + 1], NULL, 16); }
#else
  syscall(SYS_thr_set_name, -1, "plancia.elf");
#endif
  int s = -1; sostituisci(porta); for (int i = 0; i < 20 && (s = ascolta(porta)) < 0; i++) usleep(500000);
  if (s < 0) { avvisa("Plancia: porta / port %.0s%d occupata / in use", ""); return 1; }
  pthread_t p; pthread_attr_t at, st; pthread_attr_init(&at); pthread_attr_setstacksize(&at, 1 << 20); pthread_attr_init(&st); pthread_attr_setstacksize(&st, 1 << 20); pthread_attr_setdetachstate(&st, PTHREAD_CREATE_DETACHED);
  indirizzo(IP, sizeof IP); if (pthread_create(&p, &at, lavora, NULL)) return 1;
  prendi_avvia(); avvisa("Plancia\nhttp://%s:%d", IP);
  pthread_t t; if (SULLA_TV && pthread_create(&t, &st, tv, (void *)(intptr_t)porta)) return 1;
  while (!BASTA) {
    struct pollfd f = {s, POLLIN, 0}; if (conto(0) >= 12) { usleep(20000); continue; }
    if (!poll(&f, 1, 500)) continue;
    int k = accept(s, NULL, NULL);
    if (k < 0) { if (errno == EINTR || errno == ECONNABORTED || errno == EAGAIN) continue; close(s); do sleep(2); while ((s = ascolta(porta)) < 0 && !BASTA); continue; } /* dopo il riposo la rete riparte da capo */
    pthread_t o; conto(1); if (pthread_create(&o, &st, ospite, (void *)(intptr_t)k)) { close(k); conto(-1); }
  }
  close(s); for (int i = 0; i < 6000 && rimuovi_attiva(); i++) usleep(100000); /* una rimozione a metà va finita */
  prendi_chiudi(); file_chiudi();
  pthread_mutex_lock(&M); pthread_cond_signal(&C); pthread_mutex_unlock(&M); pthread_join(p, NULL); for (int i = 0; i < 400 && conto(0); i++) usleep(50000);
  for (int i = 0; i < POSTI; i++) free(CASSETTO[i].t.s);
  free(FOTO.s); free(NOTI); return 0;
}
