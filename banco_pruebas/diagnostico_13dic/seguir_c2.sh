#!/bin/bash
# Corre las J y las K por WhatsApp con las lecturas fijas de Claude, FICHA 134. Si un cambio del codigo cambio lo que
# recibe Luna en un turno, para ahi: acepta sola la linea "De los que ya te mostre" en la charla; cualquier otro cambio
# se revisa con ver_cambio.py y se acepta o se relee con aceptar.py. uso: ./seguir_c2.sh [etiqueta]
cd "$(dirname "$0")"
for i in $(seq 1 80); do
  out=$(FICHA_LECTURA=claude timeout 600 python3 diag.py ${1:-c2} $(cat ids_jk.txt) 2>&1 | grep -E "^(CAMBIO|FALTA|FIN|Traceback|[A-Za-z]+Error)")
  echo "$out" | tail -1
  echo "$out" | grep -q "^CAMBIO" || break
  otros=$(python3 ver_cambio.py | sed -n '/^@@/,/^LECTURA/p' | grep -E "^[-+]" | grep -v "De los que ya te mostré" | grep -vE "^[-+](Tienda: )?[A-Z][a-z ]+: tengo [0-9]+, te paso [0-9]+\.$" )
  if [ -n "$otros" ]; then python3 ver_cambio.py | cut -c1-600; break; fi
  python3 aceptar.py >/dev/null
done
