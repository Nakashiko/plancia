/* Plancia sulla TV: l'icona in Contenuti multimediali (una scheda e un'immagine in /user/app, registrate dalla console) e la pagina nel browser.
   L'icona nasce al primo avvio; se chi usa Plancia la elimina non torna da sola: lo ricorda SEGNO. Il modulo non scrive altro. Metodo di John Törnblom (ftpsrv), come in ps5-payload-manager di itsPLK, GPL-3.0. */
#include "lettore.h"
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#ifndef PC
#include <dlfcn.h>
#include <ps5/kernel.h>
#endif
#define CODICE "PLNC00001"
#define SEGNO "/data/plancia/icona"
__asm__(".section .rodata\n.global riq_scheda\n.hidden riq_scheda\nriq_scheda:\n.incbin \"" RIQUADRO "/param.json\"\n.global riq_icona\n.hidden riq_icona\nriq_icona:\n.incbin \"" RIQUADRO "/icon0.png\"\n.global riq_fine\n.hidden riq_fine\nriq_fine:\n.byte 0\n.text\n");
extern const char riq_scheda[], riq_icona[], riq_fine[];
static const char *const CARTELLE[] = {"/user/app/" CODICE, "/user/app/" CODICE "/sce_sys"}, *const FILE_[] = {"/user/app/" CODICE "/sce_sys/param.json", "/user/app/" CODICE "/sce_sys/icon0.png"};
static int uguale(const char *p, const char *d, size_t n) { size_t k; uint8_t *b = leggi_file(p, 4 << 20, &k); int u = b && k == n && !memcmp(b, d, n); free(b); return u; }
int riquadro_presente(void) { return uguale(FILE_[0], riq_scheda, (size_t)(riq_icona - riq_scheda)); }
static int scrivi(const char *p, const char *d, size_t n) {
  int f = open(p, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0644); if (f < 0) return errno;
  int e = 0; while (n && !e) { ssize_t k = write(f, d, n); if (k < 0 && errno == EINTR) continue; if (k <= 0) e = k ? errno : EIO; else d += k, n -= (size_t)k; }
  if (close(f) && !e) e = errno;
  return e;
}
#ifndef PC
/* Si caricano qui e non all'avvio: da sola libSceAppInstUtil resta bloccata per sempre (visto sul 14.42), e fermerebbe tutta Plancia. L'ordine conta. */
static void *libreria(int fino) {
  static const char *const L[] = {"libSceUserService.sprx", "libSceSystemService.sprx", "libSceAppInstUtil.sprx"}; static void *l[3];
  static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; pthread_mutex_lock(&m);
  for (int i = 0; i <= fino && (i == 0 || l[i - 1]); i++) if (!l[i] && (l[i] = dlopen(L[i], RTLD_LAZY)) && !i) { int (*u)(int *) = (int (*)(int *))dlsym(l[0], "sceUserServiceInitialize"), p = 256; if (u) u(&p); }
  void *r = l[fino]; pthread_mutex_unlock(&m); return r;
}
#endif
/* Lo spazio come lo mostrano le Impostazioni (provato sul 14.42: uguale al decimale). Se la funzione manca, resta il conto del disco. */
int spazio_ps5(int64_t *l, int64_t *t) {
#ifdef PC
  size_t n; char *b = (char *)leggi_file("/spazio_ps5", 64, &n), c[65]; long long x, y; if (!b) return -1;
  memcpy(c, b, n); c[n] = 0; free(b); if (sscanf(c, "%lld %lld", &x, &y) != 2) return -1;
  *l = x; *t = y; return 0;
#else
  static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; static int (*chiedi)(uint64_t *, uint64_t *); uint64_t x[4] = {0}, y[4] = {0}; void *h = libreria(1);
  pthread_mutex_lock(&m); if (!chiedi && h) chiedi = (int (*)(uint64_t *, uint64_t *))dlsym(h, "sceShellCoreUtilGetFreeSizeOfUserPartition");
  int r = chiedi ? chiedi(x, y) : -1; pthread_mutex_unlock(&m); if (r) return -1;
  *l = (int64_t)x[0]; *t = (int64_t)y[0]; return 0;
#endif
}
static int registra(void) {
#ifdef PC
  return 0;
#else
  void *l = libreria(2); if (!l) return ENOENT;
  int (*pronta)(void) = (int (*)(void))dlsym(l, "sceAppInstUtilInitialize"), (*basta)(void) = (int (*)(void))dlsym(l, "sceAppInstUtilTerminate"), (*tutte)(void *) = (int (*)(void *))dlsym(l, "sceAppInstUtilAppInstallAll");
  if (!pronta || !basta || !tutte) return ENOSYS;
  int e = pronta(); if (e && e != (int)0x80B21161) return e; /* 80B21161: già pronta */
  uint32_t h = 0; int (*una)(const char *, const char *, void *) = NULL;
  if (!kernel_dynlib_handle(-1, "libSceAppInstUtil.sprx", &h)) una = (int (*)(const char *, const char *, void *))kernel_dynlib_resolve(-1, h, "Wudg3Xe3heE"); /* sceAppInstUtilAppInstallTitleDir */
  e = una ? una(CODICE, "/user/app/", NULL) : tutte(NULL);
  basta(); return e;
#endif
}
int riquadro_crea(void) { /* 0 = fatto; se no il codice dell'errore, e di nuovo sul disco non resta nulla */
  static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER; pthread_mutex_lock(&m);
  char c[2][1024], f[2][1024]; int nate = 0, e = 0, prima[2]; struct stat s;
  for (int i = 0; i < 2; i++) { snprintf(c[i], sizeof c[i], "%s%s", RADICE, CARTELLE[i]); snprintf(f[i], sizeof f[i], "%s%s", RADICE, FILE_[i]); prima[i] = !lstat(f[i], &s); }
  for (int i = 0; i < 2 && !e; i++) { if (!mkdir(c[i], 0755)) nate |= 1 << i; else if (errno != EEXIST) e = errno; }
  if (!e) e = scrivi(f[0], riq_scheda, (size_t)(riq_icona - riq_scheda));
  if (!e) e = scrivi(f[1], riq_icona, (size_t)(riq_fine - riq_icona));
  if (!e) e = registra();
  if (e) { for (int i = 0; i < 2; i++) if (!prima[i]) unlink(f[i]); for (int i = 1; i >= 0; i--) if (nate >> i & 1) rmdir(c[i]); }
  pthread_mutex_unlock(&m); return e;
}
int riquadro_prima_volta(void) { /* -1 = niente da fare: c'è già, o è stato tolto apposta */
  char d[1024], g[1024]; struct stat s; snprintf(g, sizeof g, "%s" SEGNO, RADICE); if (riquadro_presente() || !lstat(g, &s)) return -1;
  int e = riquadro_crea(); if (!e) { snprintf(d, sizeof d, "%s/data/plancia", RADICE); mkdir(d, 0777); scrivi(g, "1", 1); }
  return e;
}
int pagina_apri(int porta) { /* apre la pagina nel browser della console */
  char u[64]; snprintf(u, sizeof u, "http://127.0.0.1:%d/", porta);
#ifdef PC
  return 0;
#else
  void *l = libreria(1); int (*apri)(const char *, void *) = l ? (int (*)(const char *, void *))dlsym(l, "sceSystemServiceLaunchWebBrowser") : NULL; return apri ? apri(u, NULL) : ENOSYS;
#endif
}
