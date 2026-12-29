/* prova: rename dice "occupato" le prime tre volte per i nomi con "occupata", sempre per quelli con "maipronta" */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <string.h>
int rename(const char *a, const char *b) {
  static int (*vera)(const char *, const char *), n; if (!vera) vera = (int (*)(const char *, const char *))dlsym(RTLD_NEXT, "rename");
  if (strstr(a, "maipronta") || (strstr(a, "occupata") && ++n % 4)) { errno = EBUSY; return -1; } return vera(a, b);
}
