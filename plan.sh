#!/usr/bin/env bash
# Ejecuta LPG, metric_ff u OPTIC sobre un dominio y un problema, y devuelve el plan
# en un formato común (aceptado por VAL).
#
# Uso: ./plan.sh -h para ver todas las opciones.

# La ayuda va en un heredoc con las opciones en una columna y la descripción en otra:
uso() {
  cat >&2 <<'AYUDA'
Uso: ./plan.sh -p <planificador> -o <dominio> -f <problema> [opciones]

-p <planificador>        planificador: lpg, ff u optic. También vale
                         la ruta al ejecutable (./lpg, ./metric_ff, ./optic-clp)

-o <fichero>             fichero de dominio

-f <fichero>             fichero de problema

-t <segundos>            tiempo máximo de ejecución [por defecto 90]

-s <número>              semilla del generador aleatorio (solo la usa LPG; FF y
                         OPTIC son deterministas) [por defecto ninguna]

-n <número>              número de soluciones; cada una mejora la anterior y se
                         devuelve la última. LPG: -n N. OPTIC: se corta tras el
                         N-ésimo plan (con 1 usa -N). FF lo ignora [por defecto 1]

-out [<fichero>]         guarda el plan en outputs/<fichero> y la salida original
                         del planificador con extensión .log en la misma carpeta.
                         Sin nombre: outputs/<problema>_<planificador>[_s<semilla>].txt

-v                       muestra la salida del planificador por consola aunque se
                         use -out (sin -out se muestra siempre)

-h                       muestra esta ayuda

Formato del plan: cabecera con líneas "; clave: valor" y una acción por línea,
"0.000: (accion arg1 arg2 ...) [0.001]". Cada paso dura 0.001: FF pone una acción
por paso, LPG se escala de pasos a milésimas y OPTIC se deja tal cual.
AYUDA
  exit 2
}

# Carpeta de los ejecutables de los planificadores y carpeta donde se guardan las salidas:
DIR_PLAN=planners
DIR_OUT=outputs

TIMEOUT=90; SEED=""; OUT=""; PLAN_ARG=""; DOM=""; PROB=""; NSOL=1; VERBOSE=""
# Se leen los argumentos a mano porque getopts no admite opciones largas como "-out":
# 'valor' comprueba que la opción '$1' lleva detrás un valor '$2' que no sea otra opción:
valor() { [ $# -ge 2 ] && [ -n "$2" ] && [[ "$2" != -* ]] || { echo "Falta el valor de $1" >&2; uso; }; }
while [ $# -gt 0 ]; do
  case $1 in
    -p)   valor "$@"; PLAN_ARG=$2; shift 2 ;;
    -o)   valor "$@"; DOM=$2;      shift 2 ;;
    -f)   valor "$@"; PROB=$2;     shift 2 ;;
    -t)   valor "$@"; TIMEOUT=$2;  shift 2 ;;
    -s)   valor "$@"; SEED=$2;     shift 2 ;;
    -n)   valor "$@"; NSOL=$2;     shift 2 ;;
    # '-out' puede ir sin nombre: si lo siguiente falta o es otra opción, se marca "AUTO"
    # y el nombre se decide más abajo, cuando ya se sabe el planificador:
    -out) if [ $# -ge 2 ] && [[ "$2" != -* ]]; then OUT=$2; shift 2; else OUT=AUTO; shift; fi ;;
    -v)   VERBOSE=1; shift ;;
    -h)   uso ;;
    *)    echo "Opción desconocida: $1" >&2; uso ;;
  esac
done
[ -n "$PLAN_ARG" ] && [ -n "$DOM" ] && [ -n "$PROB" ] || uso
[[ "$NSOL" =~ ^[1-9][0-9]*$ ]] || { echo "El número de soluciones (-n) debe ser un entero >= 1" >&2; exit 2; }
[ -f "$DOM" ]  || { echo "No existe el dominio: $DOM" >&2; exit 2; }
[ -f "$PROB" ] || { echo "No existe el problema: $PROB" >&2; exit 2; }

# Tipo de planificador y ejecutable
nombre=$(basename "$PLAN_ARG" | tr '[:upper:]' '[:lower:]')
case $nombre in
  *lpg*)   TIPO=lpg;   BIN_DEF=./$DIR_PLAN/lpg ;;
  *optic*) TIPO=optic; BIN_DEF=./$DIR_PLAN/optic-clp ;;
  *ff*)    TIPO=ff;    BIN_DEF=./$DIR_PLAN/metric_ff ;;
  *) echo "Planificador desconocido: $PLAN_ARG (usa lpg, ff u optic)" >&2; exit 2 ;;
esac
if [ -f "$PLAN_ARG" ]; then BIN=$PLAN_ARG; else BIN=$BIN_DEF; fi
case $BIN in */*) ;; *) BIN="./$BIN" ;; esac   # "lpg" -> "./lpg"
[ -x "$BIN" ] || { echo "No se encuentra el ejecutable $BIN (o no tiene permiso de ejecución)" >&2; exit 2; }

# 'stdbuf' solo funciona con ejecutables de 64 bits; el quinto byte del ELF es 1 si es de 32:
SB=(stdbuf -oL)
[ "$(od -An -tu1 -j4 -N1 "$BIN" | tr -d ' ')" = 1 ] && SB=()

# Con "-out" sin nombre: el del problema sin ruta ni extensión, más el planificador
# (y la semilla si es LPG, para no pisar ejecuciones con semillas distintas):
if [ "$OUT" = AUTO ]; then
  base=$(basename "$PROB"); base=${base%.*}
  OUT="${base}_${TIPO}"
  [ -n "$SEED" ] && [ "$TIPO" = lpg ] && OUT="${OUT}_s${SEED}"
  OUT="$OUT.txt"
fi
[ -n "$OUT" ] && { OUT="$DIR_OUT/$OUT"; mkdir -p "$(dirname "$OUT")"; }

# La salida del planificador se ve por consola si no hay -out o si se pide con -v
MOSTRAR=""
{ [ -z "$OUT" ] || [ -n "$VERBOSE" ]; } && MOSTRAR=1

if [ -n "$SEED" ] && [ "$TIPO" != lpg ]; then
  echo "Aviso: $TIPO es determinista, la semilla $SEED se ignora." >&2
fi
if [ "$NSOL" -gt 1 ] && [ "$TIPO" = ff ]; then
  echo "Aviso: metric_ff solo devuelve una solución, -n $NSOL se ignora." >&2
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'echo "Abortado." >&2; [ -n "$PID" ] && kill "$PID" 2>/dev/null; exit 130' INT TERM

# Ejecuta el planificador guardando su salida en $tmp/salida.log.
# Sin -out, además la muestra por consola (por stderr) a medida que se produce.
# stdbuf -oL (si el ejecutable es de 64 bits) obliga al planificador a escribir línea a línea en vez de en bloques.
# El planificador escribe en $tmp/bruto.log en segundo plano y tail lo va leyendo;
# así, si el filtro decide cortar (OPTIC con -n > 1), se puede matar al planificador.
PID=""
ejecutar() {
  "$@" > "$tmp/bruto.log" 2>&1 &
  PID=$!
  if [ -n "$MOSTRAR" ]; then
    tail -s 0.1 -n +1 --pid="$PID" -f "$tmp/bruto.log" | filtro | tee "$tmp/salida.log" >&2
  else
    tail -s 0.1 -n +1 --pid="$PID" -f "$tmp/bruto.log" | filtro > "$tmp/salida.log"
  fi
  kill "$PID" 2>/dev/null   # por si el filtro cortó antes de que terminase
  wait "$PID"
}

# Filtro de la salida: quita los "\r" y las líneas en blanco que algunos planificadores (OPTIC)
# escriben antes de empezar y deja pasar el resto. Con OPTIC y -n > 1, además termina tras el N-ésimo
# plan, y ejecutar() detiene entonces a OPTIC.
filtro() {
  # mawk (el awk por defecto en Ubuntu) lee la entrada en bloques; -W interactive
  # le obliga a procesarla línea a línea, para que la salida se vea según llega:
  local awk_cmd=(awk)
  awk -W version 2>&1 | grep -qi mawk && awk_cmd=(awk -W interactive)

  # 'cortar' vale 1 si hay que parar tras el plan número 'n':
  local cortar=0
  [ "$TIPO" = optic ] && [ "$NSOL" -gt 1 ] && cortar=1

  "${awk_cmd[@]}" -v n="$NSOL" -v pid="$PID" -v cortar="$cortar" '
    # OPTIC escribe un montón de "\r" al principio, que los editores enseñan como líneas en
    # blanco; se quitan todos (en un log no sirven para nada):
                                                     { gsub(/\r/, "") }
    # Mientras no haya salido ninguna línea con texto, las vacías se saltan:
    !empezado && NF == 0                             { next }
                                                     { empezado = 1; print; fflush() }
    cortar && /^; Plan found/                        { k++ }
    cortar && k >= n && /^[0-9.]+:[[:space:]]*\(/    { dentro = 1 }
    dentro && /^[[:space:]]*$/                       { system("kill " pid " 2>/dev/null"); exit }'
}

[ -n "$MOSTRAR" ] && echo "===== Salida de $TIPO =====" >&2

# Ejecución
t0=$(date +%s.%N)
case $TIPO in
  lpg)
    opts=(-o "$DOM" -f "$PROB" -n "$NSOL" -timesteps -out "$tmp/plan" -cputime "$TIMEOUT")
    [ -n "$SEED" ] && opts+=(-seed "$SEED")
    ejecutar timeout "$((TIMEOUT + 5))" "${SB[@]}" "$BIN" "${opts[@]}" ;;
  ff)
    ejecutar timeout "$TIMEOUT" "${SB[@]}" "$BIN" -o "$DOM" -f "$PROB" ;;
  optic)
    if [ "$NSOL" -eq 1 ]; then
      ejecutar timeout "$TIMEOUT" "${SB[@]}" "$BIN" -N "$DOM" "$PROB"
    else
      ejecutar timeout "$TIMEOUT" "${SB[@]}" "$BIN" "$DOM" "$PROB"
    fi ;;
esac
codigo=$?
t1=$(date +%s.%N)
tiempo=$(awk -v a="$t0" -v b="$t1" 'BEGIN{printf "%.2f", b-a}')

# Extracción del plan: una línea "inicio|duración|(accion ...)" por acción, en segundos.
# Las tres salidas se llevan a la misma escala que OPTIC: 1 paso = 0.001 s.
case $TIPO in
  lpg)
    # LPG escribe el último plan en $tmp/plan (y cada solución en plan_N.SOL).
    # Formato "T: (ACCION ...) [D]", con T y D en pasos -> se multiplican por 0.001.
    src="$tmp/plan"; [ -f "$src" ] || src=$(ls "$tmp"/plan_*.SOL 2>/dev/null | sort -V | tail -1)
    if [ -n "$src" ] && [ -f "$src" ]; then
      awk '/^[[:space:]]*[0-9.]+:[[:space:]]*\(/ {
             t = $1; sub(/:$/, "", t)
             a = $0; sub(/^[^(]*/, "", a); sub(/\)[^)]*$/, ")", a)
             d = 1; if (match($0, /\[[0-9.]+\]/)) d = substr($0, RSTART + 1, RLENGTH - 2)
             printf "%.3f|%.3f|%s\n", t * 0.001, d * 0.001, a
           }' "$src" > "$tmp/acciones"
    fi ;;
  ff)
    # "step    0: ACCION ARGS" / "        1: ACCION ARGS" -> la acción i empieza en i*0.001
    sed -nE 's/^[[:space:]]*(step)?[[:space:]]*([0-9]+):[[:space:]]+(.*[^[:space:]])[[:space:]]*$/\2|(\3)/p' \
      "$tmp/salida.log" \
      | awk -F'|' '{ printf "%.3f|0.001|%s\n", $1 * 0.001, $2 }' > "$tmp/acciones" ;;
  optic)
    # "0.000: (accion ...)  [0.001]"; se queda con el último bloque de plan (con -N solo hay uno)
    awk '/^; Plan found/ { n = 0; delete p }
         /^[0-9.]+:[[:space:]]*\(/ {
           t = $1; sub(/:$/, "", t)
           a = $0; sub(/^[^(]*/, "", a); sub(/\)[^)]*$/, ")", a)
           d = 0.001; if (match($0, /\[[0-9.]+\]/)) d = substr($0, RSTART + 1, RLENGTH - 2)
           p[++n] = sprintf("%.3f|%.3f|%s", t, d, a)
         }
         END { for (i = 1; i <= n; i++) print p[i] }' "$tmp/salida.log" > "$tmp/acciones" ;;
esac
touch "$tmp/acciones"

nacc=$(wc -l < "$tmp/acciones" | tr -d ' ')
if [ "$TIPO" = ff ]; then
  pasos=$nacc   # FF da un plan secuencial
else
  pasos=$(cut -d'|' -f1 "$tmp/acciones" | sort -u | wc -l | tr -d ' ')
fi

case $TIPO in
  lpg)   nsols=$(ls "$tmp"/plan_*.SOL 2>/dev/null | wc -l | tr -d ' ') ;;
  optic) nsols=$(grep -c '^; Plan found' "$tmp/salida.log") ;;
  ff)    nsols=$([ "$nacc" -gt 0 ] && echo 1 || echo 0) ;;
esac

if   [ "$nacc" -gt 0 ];     then estado=ok
elif [ "$codigo" -eq 124 ]; then estado=timeout
else                             estado=sin_plan; fi

# Salida en formato común
{
  echo "; planificador: $TIPO ($BIN)"
  echo "; dominio: $DOM"
  echo "; problema: $PROB"
  echo "; semilla: ${SEED:-ninguna}$([ "$TIPO" != lpg ] && [ -n "$SEED" ] && echo ' (ignorada)')"
  echo "; timeout: ${TIMEOUT}s"
  echo "; estado: $estado"
  echo "; tiempo: ${tiempo}s"
  echo "; soluciones: $nsols (pedidas: $NSOL)"
  echo "; acciones: $nacc"
  echo "; pasos_paralelos: $pasos"
  awk -F'|' '{ printf "%s: %s [%s]\n", $1, tolower($3), $2 }' "$tmp/acciones"
} > "$tmp/plan_final"

# Si se ha mostrado la salida del planificador, separamos el plan con una cabecera
[ -n "$MOSTRAR" ] && { echo; echo "===== Plan ====="; } >&2

if [ -n "$OUT" ]; then
  cat "$tmp/plan_final"
  cp "$tmp/plan_final" "$OUT"
  cp "$tmp/salida.log" "${OUT%.*}.log"
  echo "Plan guardado en $OUT (salida original en ${OUT%.*}.log)" >&2
else
  cat "$tmp/plan_final"
fi

[ "$estado" = ok ]