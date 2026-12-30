#!/bin/bash
# Runs the tests in prove/. Build first with ./build.sh.
#   ./test.sh module   the program (out/plancia-pc) on made-up consoles, and what out/plancia.elf asks of the PS5
#   ./test.sh pages    the page in a real browser: needs Python's playwright and PLANCIA_BROWSER (chrome, msedge...)
# The module tests need Linux, openssl, gcc and permission to create user namespaces.
set -uo pipefail
cd "$(dirname "$0")"; W=$(mktemp -d); trap 'rm -rf -- "$W"' EXIT; MALE=0; PY=${PYTHON:-python3}
# a suite passes only if it ends well AND its last line says "N su N" (N of N)
esito() { local r u; r=$(cat "$W/$1.esito" 2>/dev/null || echo 99); u=$(grep -E '^[0-9]+ su [0-9]+' "$W/$1.txt" | tail -1); if [ "$r" = 0 ] && [[ $u =~ ^([0-9]+)\ su\ ([0-9]+) ]] && [ "${BASH_REMATCH[1]}" = "${BASH_REMATCH[2]}" ]; then echo "PASS $1: ${BASH_REMATCH[1]}"; else MALE=1; echo "FAIL $1 (exit $r, ${u:-no result})"; grep -E '^NO' "$W/$1.txt" || true; tail -15 "$W/$1.txt"; fi; }
fai() { local n=$1; shift; timeout 300 "$@" > "$W/$n.txt" 2>&1; echo $? > "$W/$n.esito"; }
case ${1:-} in
module)
  P=$PWD/out/plancia-pc; "$PY" prove/finta.py "$W/case" > /dev/null || exit 1
  for t in file guarda scambio prendi negozio riavvia; do fai $t "$PY" prove/prova_$t.py "$P" & done; fai modulo "$PY" prove/prova_modulo.py "$P" "$W/case" & wait
  for t in file guarda scambio prendi negozio riavvia modulo; do esito $t; done
  bash prove/prova_simboli.sh || MALE=1 ;;
pages)
  "$PY" web/cuci.py "$W/q.html" http://versioni.prova:9191 && "$PY" web/cuci.py "$W/v.html" || exit 1; E=prove/esempio.json
  pag() { local n=$1 f=$2; shift 2; fai "$n" "$PY" -X utf8 "prove/$f.py" "$@"; }
  # three or four at a time: each opens its own browser
  pag conti prova_conti_pagina "$W/q.html" & pag fermi prova_fermi_pagina "$W/q.html" "$W/q-tv.html" & pag crash prova_crash_pagina "$W/q.html" "$W/q-tv.html" & pag tv prova_tv "$W/v-tv.html" $E & wait
  pag scarica_pagina prova_scarica_pagina "$W/q.html" "$W/q-tv.html" $E & pag file_pagina prova_file_pagina "$W/q.html" "$W/q-tv.html" $E & pag grafica prova_grafica "$W/v.html" "$W/v-tv.html" $E & wait
  pag guarda_pagina prova_guarda_pagina "$W/q.html" "$W/q-tv.html" $E & pag scambio_pagina prova_scambio_pagina "$W/q.html" "$W/q-tv.html" $E & pag riavvia_pagina prova_riavvia_pagina "$W/v.html" "$W/v-tv.html" & wait
  pag vetrina_pagina prova_vetrina_pagina "$W/v.html" "$W/v-tv.html" & pag nuova_pagina prova_nuova_pagina "$W/v.html" "$W/v-tv.html" & wait
  for t in conti fermi crash tv scarica_pagina file_pagina grafica guarda_pagina scambio_pagina riavvia_pagina vetrina_pagina nuova_pagina; do esito $t; done ;;
*) echo "usage: ./test.sh module|pages"; exit 2 ;;
esac
exit $MALE
