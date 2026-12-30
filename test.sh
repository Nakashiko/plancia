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
  for t in file scambio prendi negozio; do fai $t "$PY" prove/prova_$t.py "$P" & done; fai modulo "$PY" prove/prova_modulo.py "$P" "$W/case" & wait
  for t in file scambio prendi negozio modulo; do esito $t; done
  bash prove/prova_simboli.sh || MALE=1 ;;
pages)
  "$PY" web/cuci.py "$W/q.html" http://versioni.prova:9191 && "$PY" web/cuci.py "$W/v.html" || exit 1; E=prove/esempio.json
  fai conti "$PY" -X utf8 prove/prova_conti_pagina.py "$W/q.html"; esito conti
  fai fermi "$PY" -X utf8 prove/prova_fermi_pagina.py "$W/q.html" "$W/q-tv.html"; esito fermi
  fai crash "$PY" -X utf8 prove/prova_crash_pagina.py "$W/q.html" "$W/q-tv.html"; esito crash
  for t in scarica file scambio; do fai ${t}_pagina "$PY" -X utf8 prove/prova_${t}_pagina.py "$W/q.html" "$W/q-tv.html" $E; esito ${t}_pagina; done
  fai tv "$PY" -X utf8 prove/prova_tv.py "$W/v-tv.html" $E; esito tv ;;
*) echo "usage: ./test.sh module|pages"; exit 2 ;;
esac
exit $MALE
