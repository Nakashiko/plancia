#!/bin/bash
# Builds out/plancia.elf (PS5) and out/plancia-pc (the same program for the PC, with memory checks, used by the tests).
# usage: ./build.sh [address of a versions service, see servizio/]
# needs: PS5_PAYLOAD_SDK, clang-18, lld-18, gcc, python3, curl. zlib and Mbed TLS are downloaded once into build/ and checked against their SHA-256.
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd); F=${1:-}; B=$R/build; D=${PLANCIA_DEPS:-$B/deps}; Z=$D/zlib-1.4; W=$D/mbed/mbedtls-3.6.8; O=$D/mbed/pronta
: "${PS5_PAYLOAD_SDK:?set PS5_PAYLOAD_SDK to the folder of ps5-payload-dev/sdk (firmware 14.42 needs commit dfcd88c or later)}"; export PS5_PAYLOAD_SDK
[[ -z $F || $F =~ ^https?://[A-Za-z0-9.:-]+$ ]] || { echo "invalid address"; exit 1; }
mkdir -p "$B" "$D" "$R/out"
prendi() { [ -f "$D/$1" ] || { curl -fL --proto '=https' -o "$D/$1.part" "$2"; mv "$D/$1.part" "$D/$1"; }; echo "$3  $D/$1" | sha256sum -c --quiet; }
prendi zlib-1.4.tar.gz https://github.com/madler/zlib/releases/download/v1.4/zlib-1.4.tar.gz 02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584
prendi mbedtls-3.6.8.tar.bz2 https://github.com/Mbed-TLS/mbedtls/releases/download/mbedtls-3.6.8/mbedtls-3.6.8.tar.bz2 bc54b818e87f49c0b3281dd85d24adaede0e63b4e822e3fbd49c005a38b9595b
[ -d "$Z" ] || tar xzf "$D/zlib-1.4.tar.gz" -C "$D"
PLANCIA_DEPS=$D MBEDTLS_TAR=$D/mbedtls-3.6.8.tar.bz2 bash "$R/terzi/mbedtls.sh"
python3 "$R/web/cuci.py" "$B/pagina.html" "$F"; python3 "$R/web/radici.py" "$R/terzi/cacert.pem" "$B/radici.bin"
cd "$R"   # relative paths: the ELF must not depend on where the sources are
COM=(-std=gnu11 -Wall -Wextra '-DRADICI="build/radici.bin"' '-DMBEDTLS_USER_CONFIG_FILE="terzi/mbedtls_plancia.h"' -I. -I"$W/include" '-DPAGINA="build/pagina.html"' '-DPAGINA_TV="build/pagina-tv.html"' "-DFONTE=\"$F\"" '-DRIQUADRO="riquadro"' -I"$Z" -Iterzi)
S=(src/{main,lettore,diagnosi,rimuovi,file,guarda,scambio,riquadro,testi,sqlite_min,rete,prendi,negozio,firma,zip,monta}.c "$Z"/{adler32,crc32,compress,deflate,trees,zutil,inflate,inffast,inftrees}.c)
gcc "${COM[@]}" -DPC -D_GNU_SOURCE -O1 -g -fsanitize=address,undefined "${S[@]}" "$O"/pc/*.o -lpthread -o out/plancia-pc & a=$!
"$PS5_PAYLOAD_SDK/bin/prospero-clang" "${COM[@]}" -O2 -Wl,-s -Wl,--gc-sections "${S[@]}" -Wl,--start-lib "$O"/ps5/*.o -Wl,--end-lib -o out/plancia.elf & b=$!
wait $a; wait $b; sha256sum out/plancia.elf
