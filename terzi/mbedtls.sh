#!/bin/bash
# Prepara Mbed TLS 3.6.8 (Apache-2.0 o GPL-2.0-or-later) per la PS5 e per il gemello sul PC. Rifà il lavoro solo se cambia la configurazione. Lo chiama compila.sh.
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); T=${PLANCIA_DEPS:-$HOME/plancia/ps5}; W=$T/mbed/mbedtls-3.6.8; O=$T/mbed/pronta; A=${MBEDTLS_TAR:-$R/../terzi-mbedtls/mbedtls-3.6.8.tar.bz2}; H=$R/terzi/mbedtls_plancia.h
[ -d "$W" ] || { echo "bc54b818e87f49c0b3281dd85d24adaede0e63b4e822e3fbd49c005a38b9595b  $A" | sha256sum -c --quiet; mkdir -p "$T/mbed"; tar xjf "$A" -C "$T/mbed"; }
F=$(sha256sum "$H" "$0" | sha256sum | cut -c1-16); [ -f "$O/$F" ] && exit 0
mkdir -p "$O/ps5" "$O/pc"; rm -f "$O"/ps5/*.o "$O"/pc/*.o; I=(-I"$W/include" -I"$W/library" "-DMBEDTLS_USER_CONFIG_FILE=\"$H\"")
printf '%s\n' "$W"/library/*.c | xargs -P 4 -I{} sh -c 'n=$(basename "$1" .c); shift; "$@" -o "'"$O"'/ps5/$n.o" "'"$W"'/library/$n.c"' _ {} "$PS5_PAYLOAD_SDK/bin/prospero-clang" -std=gnu11 -O2 -maes -mpclmul -msse2 -ffunction-sections -fdata-sections "${I[@]}" -c
printf '%s\n' "$W"/library/*.c | xargs -P 4 -I{} sh -c 'n=$(basename "$1" .c); shift; "$@" -o "'"$O"'/pc/$n.o" "'"$W"'/library/$n.c"' _ {} gcc -std=gnu11 -O2 -g "${I[@]}" -c
[ "$(ls "$O"/ps5/*.o | wc -l)" = "$(ls "$W"/library/*.c | wc -l)" ]; touch "$O/$F"; echo "Mbed TLS pronta"
