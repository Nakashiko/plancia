/* Leggere un archivio zip: l'elenco sta in fondo al file, e ogni voce si controlla prima di toccare il disco. */
#ifndef ZIP_H
#define ZIP_H
#include <stdint.h>
typedef struct { char *n; int64_t dove, stretta, larga; uint32_t crc; int metodo, cartella; } ZVoce; /* n: con le barre dritte, senza ".." né radice; una cartella non ha la barra in fondo */
typedef struct { int f, n; int64_t b; ZVoce *v; char *nomi; } Zip;
const char *zip_apri(Zip *z, int f);                       /* NULL = letto e tutto in ordine */
/* in un file (g >= 0) o in memoria (m, grande quanto v->larga) */
const char *zip_estrai(const Zip *z, const ZVoce *v, int g, uint8_t *m, volatile int *basta, volatile int64_t *fatti);
void zip_chiudi(Zip *z);
#endif
