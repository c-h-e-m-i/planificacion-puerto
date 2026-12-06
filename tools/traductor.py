from collections import Counter


def validar(cfg):
    """Comprueba una configuración (generada o escrita a mano) y devuelve '(errores, avisos)'.
    Con errores el PDDL saldría mal formado; con avisos se genera, pero puede no tener solución."""
    errores, avisos = [], []
    n = cfg['n_muelles']

    # Las listas por muelle tienen que tener una entrada por muelle:
    for clave in ('pilas', 'alturas_max', 'gruas', 'contenedores'):
        if len(cfg[clave]) != n:
            errores.append(f"'{clave}' tiene {len(cfg[clave])} entradas y hay {n} muelles")
    if errores:
        return errores, avisos

    # Cada muelle necesita al menos una pila, altura 1 y una grúa:
    for m in range(n):
        if cfg['pilas'][m] < 1 or cfg['alturas_max'][m] < 1 or cfg['gruas'][m] < 1:
            errores.append(f"D{m+1}: 'pilas', 'alturas_max' y 'gruas' tienen que ser >= 1")

        # 'contenedores[m]' tiene que tener una entrada por pila y ninguna puede pasarse de la altura:
        if len(cfg['contenedores'][m]) != cfg['pilas'][m]:
            errores.append(f"D{m+1}: 'contenedores' tiene {len(cfg['contenedores'][m])} pilas y 'pilas' dice {cfg['pilas'][m]}")
        for i, c in enumerate(cfg['contenedores'][m]):
            if not 0 <= c <= cfg['alturas_max'][m]:
                errores.append(f"D{m+1}, pila {i}: {c} contenedores y la altura máxima es {cfg['alturas_max'][m]}")

    # Cada objetivo tiene que señalar un contenedor que exista y un muelle destino válido:
    vistos = set()
    for m, i, p, d in cfg['contenedores_obj']:
        if not (0 <= m < n and 0 <= i < len(cfg['contenedores'][m]) and 0 <= p < cfg['contenedores'][m][i]):
            errores.append(f"objetivo {(m, i, p, d)}: no hay contenedor en esa posición")
        if not 0 <= d < n:
            errores.append(f"objetivo {(m, i, p, d)}: el muelle destino {d} no existe")
        if (m, i, p) in vistos:
            errores.append(f"objetivo {(m, i, p, d)}: ese contenedor ya tiene otro destino")
        vistos.add((m, i, p))

    # Las cintas tienen que unir dos muelles distintos que existan:
    for o, d in cfg['cintas']:
        if not (0 <= o < n and 0 <= d < n) or o == d:
            errores.append(f"cinta {(o, d)}: no válida")
    if errores:
        return errores, avisos

    # A partir de aquí ya no son errores, solo cosas que hacen imposible el problema:
    if not cfg['contenedores_obj']:
        avisos.append("no hay contenedores objetivo: el problema está resuelto desde el principio")

    # Ningún muelle puede recibir más objetivos de los que le caben:
    por_destino = Counter(d for _, _, _, d in cfg['contenedores_obj'])
    for d, k in por_destino.items():
        if k > cfg['pilas'][d] * cfg['alturas_max'][d]:
            avisos.append(f"D{d+1} recibe {k} objetivos y solo le caben {cfg['pilas'][d] * cfg['alturas_max'][d]}")

    # Cada objetivo tiene que poder llegar a su destino siguiendo las cintas:
    for m, i, p, d in cfg['contenedores_obj']:
        if d not in alcanzables(n, cfg['cintas'], m):
            avisos.append(f"objetivo {(m, i, p, d)}: no hay camino de cintas de D{m+1} a D{d+1}")

    # Un objetivo ya está cumplido si su destino es su propio muelle y todo lo que tiene encima
    # también es objetivo; si pasa con todos, el planificador no tiene nada que hacer:
    objetivos = {(m, i, p) for m, i, p, _ in cfg['contenedores_obj']}
    cumplidos = [o for o in cfg['contenedores_obj']
                 if o[3] == o[0] and all((o[0], o[1], q) in objetivos
                                         for q in range(o[2] + 1, cfg['contenedores'][o[0]][o[1]]))]
    if cfg['contenedores_obj'] and len(cumplidos) == len(cfg['contenedores_obj']):
        avisos.append("todos los objetivos se cumplen ya en el estado inicial: el plan será vacío")

    return errores, avisos


def alcanzables(n, cintas, origen):
    """Muelles a los que se llega desde 'origen' siguiendo las cintas (incluido él mismo)."""
    vistos, pendientes = {origen}, [origen]
    while pendientes:
        m = pendientes.pop()
        for o, d in cintas:
            if o == m and d not in vistos:
                vistos.add(d)
                pendientes.append(d)
    return vistos


def a_pddl(cfg, nombre='portInstance', comentario=None):
    """Traduce una configuración al texto PDDL del problema."""
    n = cfg['n_muelles']

    # Nombres de los muelles: "D1", "D2", ...
    D = [f"D{m+1}" for m in range(n)]

    # Las pilas se numeran seguidas en todos los muelles (las de D1 primero, luego las de D2...),
    # así que 'S[m][i]' es el nombre de la pila 'i' del muelle 'm':
    S, k = [], 1
    for m in range(n):
        S.append([f"S{k + i}" for i in range(cfg['pilas'][m])])
        k += cfg['pilas'][m]

    # Lo mismo con las grúas: 'K[m]' es la lista de grúas del muelle 'm':
    K, k = [], 1
    for m in range(n):
        K.append([f"K{k + j}" for j in range(cfg['gruas'][m])])
        k += cfg['gruas'][m]

    # Una cinta "T" por cada tupla de 'cintas', en el mismo orden:
    T = [f"T{t+1}" for t in range(len(cfg['cintas']))]

    # Las alturas van de "H0" a la altura máxima más grande de todos los muelles:
    hmax = max(cfg['alturas_max'])
    H = [f"H{h}" for h in range(hmax + 1)]

    # Para saber rápido si un contenedor es objetivo y a dónde va, pasamos la lista a un diccionario
    # que va de '(m, i, p)' al muelle destino:
    destino = {(m, i, p): d for m, i, p, d in cfg['contenedores_obj']}

    # Numeramos los contenedores de abajo arriba empezando por la primera pila de D1.
    # 'pila_cont[m][i]' es la lista de nombres de esa pila, de la base a la cima:
    pila_cont, k = [], 1
    normales, objetivos = [], []
    for m in range(n):
        pila_cont.append([])
        for i, c in enumerate(cfg['contenedores'][m]):
            nombres = [f"C{k + p}" for p in range(c)]
            pila_cont[m].append(nombres)
            k += c

            # Cada contenedor va a la lista de su tipo según si aparece en 'destino':
            for p, cont in enumerate(nombres):
                (objetivos if (m, i, p) in destino else normales).append(cont)

    L = []

    # Si nos pasan un comentario, lo ponemos arriba con ";" delante de cada línea:
    if comentario:
        L += [f"; {linea}" for linea in comentario.splitlines()]

    L.append(f"(define (problem {nombre})")
    L.append("    (:domain port)")

    # Objetos agrupados por tipo (las cintas y los tipos de contenedor solo si hay alguno):
    L.append("    (:objects")
    L.append(f"        {' '.join(D)} - dock")
    L.append(f"        {' '.join(s for fila in S for s in fila)} - stack")
    L.append(f"        {' '.join(g for fila in K for g in fila)} - crane")
    if T:
        L.append(f"        {' '.join(T)} - conveyor")
    L.append(f"        {' '.join(H)} - height")
    if normales:
        L.append(f"        {' '.join(normales)} - normal")
    if objetivos:
        L.append(f"        {' '.join(objetivos)} - goal")
    L.append("    )")

    L.append("    (:init")

    # Un objetivo está "available" en su muelle si justo encima no tiene un normal
    # (o sea, si está en la cima o tiene otro objetivo encima):
    disponibles = []
    for m in range(n):
        for i, nombres in enumerate(pila_cont[m]):
            for p, cont in enumerate(nombres):
                if (m, i, p) not in destino:
                    continue
                encima_es_objetivo = p + 1 < len(nombres) and (m, i, p + 1) in destino
                if p == len(nombres) - 1 or encima_es_objetivo:
                    disponibles.append(f"(available {cont} {D[m]})")
    if disponibles:
        L.append("        ;contenedores objetivo sin un normal justo encima")
        L.append("        " + " ".join(disponibles))
        L.append("")

    # Cada pila pertenece a su muelle:
    L.append("        ;pilas")
    L.append("        " + " ".join(f"(attached {S[m][i]} {D[m]})" for m in range(n) for i in range(cfg['pilas'][m])))

    # Por cada pila, los "on" de abajo arriba y su "top" (si está vacía, la cima es la propia pila):
    for m in range(n):
        for i, nombres in enumerate(pila_cont[m]):
            hechos, debajo = [], S[m][i]
            for cont in nombres:
                hechos.append(f"(on {cont} {debajo})")
                debajo = cont
            hechos.append(f"(top {debajo} {S[m][i]})")
            L.append("        " + " ".join(hechos))
    L.append("")

    # Cada grúa está en su muelle y empieza vacía:
    L.append("        ;gruas")
    L.append("        " + " ".join(f"(located {g} {D[m]})" for m in range(n) for g in K[m]))
    L.append("        " + " ".join(f"(emptyCrane {g})" for fila in K for g in fila))
    L.append("")

    # Cada cinta va de 'o' a 'd' y empieza vacía:
    if T:
        L.append("        ;cintas transportadoras")
        L.append("        " + " ".join(f"(direction {T[t]} {D[o]} {D[d]})" for t, (o, d) in enumerate(cfg['cintas'])))
        L.append("        " + " ".join(f"(emptyConveyor {t})" for t in T))
        L.append("")

    # Altura máxima de cada muelle y altura actual de cada pila (= número de contenedores):
    L.append("        ;alturas")
    L.append("        " + " ".join(f"(maxHeight {D[m]} H{cfg['alturas_max'][m]})" for m in range(n)))
    L.append("        " + " ".join(f"(currentHeight {S[m][i]} H{c})"
                                    for m in range(n) for i, c in enumerate(cfg['contenedores'][m])))

    # "lower" para todos los pares 'h1 < h2' y "next" para los consecutivos:
    L.append("        " + " ".join(f"(lower H{a} H{b})" for a in range(hmax + 1) for b in range(a + 1, hmax + 1)))
    L.append("        " + " ".join(f"(next H{h} H{h + 1})" for h in range(hmax)))
    L.append("    )")

    # El objetivo: cada contenedor objetivo "available" en su muelle destino.
    # Buscamos su nombre en 'pila_cont' con la posición '(m, i, p)':
    L.append("    (:goal (and")
    for m, i, p, d in cfg['contenedores_obj']:
        L.append(f"        (available {pila_cont[m][i][p]} {D[d]})")
    L.append("    ))")
    L.append(")")

    return "\n".join(L) + "\n"


# Comentario que acompaña a cada clave en el texto de la configuración (solo las que lo necesitan):
EXPLICACION = {
    'contenedores_obj': "# (muelle_origen, pila, altura, muelle_destino)",
}


def texto_config(cfg):
    """Escribe 'cfg' con el formato del .txt ("clave = valor," por línea), para que el comentario
    del PDDL se pueda copiar a un .txt y leerlo con '-c' con solo quitar los ";"."""
    lineas = []
    for clave, valor in cfg.items():
        linea = f"{clave} = {valor},"

        # Si la clave tiene explicación, va detrás de la coma; en el .txt el "#" es un comentario,
        # así que se sigue pudiendo leer:
        if clave in EXPLICACION:
            linea += f"  {EXPLICACION[clave]}"
        lineas.append(linea)
    return "\n".join(lineas)


def guardar_pddl(cfg, ruta, nombre='portInstance', comentario=None, validar_cfg=False):
    """Escribe el PDDL de 'cfg' en 'ruta' (o lo saca por pantalla si 'ruta' es "-").
    Si 'validar_cfg' es True, primero valida: con errores lanza 'ValueError'.
    Devuelve la lista de avisos (vacía si no se valida o si todo pinta bien)."""
    avisos = []
    if validar_cfg:
        errores, avisos = validar(cfg)
        if errores:
            raise ValueError("Configuración no válida:\n  - " + "\n  - ".join(errores))

    # Si no nos pasan comentario, ponemos la configuración para saber de dónde sale el problema:
    if comentario is None:
        comentario = texto_config(cfg)
    texto = a_pddl(cfg, nombre, comentario)

    # Con "-" lo imprimimos en vez de guardarlo (útil para redirigirlo o mirarlo rápido):
    if ruta == '-':
        print(texto, end='')
        return avisos

    # 'newline="\n"' para que no salgan finales de línea de Windows aunque lo ejecutes allí:
    with open(ruta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(texto)
    return avisos


# Claves que tiene que tener una configuración, en el orden en que las escribimos:
CLAVES = ('n_muelles', 'pilas', 'alturas_max', 'gruas', 'contenedores', 'contenedores_obj', 'cintas')


def leer_config(ruta):
    """Lee un .txt con líneas tipo "clave=valor," y devuelve el diccionario de la configuración."""
    import ast

    with open(ruta, encoding='utf-8') as f:
        texto = f.read()

    # El formato es justo el de los argumentos de 'dict(...)', así que lo envolvemos y dejamos que
    # Python lo analice (la coma final y los comentarios con "#" se aceptan solos).
    # Ojo, no lo ejecutamos: 'ast.literal_eval' solo acepta números, listas, tuplas y demás literales:
    try:
        llamada = ast.parse(f"dict(\n{texto}\n)", mode='eval').body
        cfg = {k.arg: ast.literal_eval(k.value) for k in llamada.keywords}
    except (SyntaxError, ValueError) as e:
        raise ValueError(f"No se puede leer '{ruta}': revisa que cada línea sea \"clave=valor,\" ({e})")

    # Comprobamos que estén todas las claves y que no sobre ninguna (seguramente sería una errata):
    faltan = [c for c in CLAVES if c not in cfg]
    sobran = [c for c in cfg if c not in CLAVES]
    if faltan or sobran:
        partes = []
        if faltan:
            partes.append(f"faltan {', '.join(faltan)}")
        if sobran:
            partes.append(f"sobran {', '.join(sobran)}")
        raise ValueError(f"'{ruta}': {'; '.join(partes)}")

    # Devolvemos las claves siempre en el mismo orden para que el comentario del PDDL quede bonito:
    return {c: cfg[c] for c in CLAVES}


def main():
    import argparse
    import os
    import random
    import sys

    ap = argparse.ArgumentParser(
        description="Traduce una configuración del puerto a un problema PDDL.",
        epilog="Ejemplos:\n"
               "  python3 traductor.py -n dificil -s 7\n"
               "  python3 traductor.py -c mi_config.txt -v\n"
               "  python3 traductor.py -n normal -o -        (lo saca por pantalla)\n"
               "  python3 traductor.py -n normal -s 7 -i     (imposible, modo al azar)\n"
               "  python3 traductor.py -n normal -s 7 -i cintas",
        formatter_class=argparse.RawDescriptionHelpFormatter)

    # O se genera a partir de un nivel o se lee de un fichero, pero no las dos cosas a la vez:
    origen = ap.add_mutually_exclusive_group(required=True)
    origen.add_argument('-n', '--nivel', help="nivel de dificultad del generador (trivial, facil, normal, dificil...)")
    origen.add_argument('-c', '--config', help="fichero .txt con la configuración escrita a mano")

    ap.add_argument('-s', '--semilla', type=int, help="semilla del generador (solo con -n; si no, una al azar)")
    ap.add_argument('-o', '--salida', help="fichero .pddl de salida (\"-\" para sacarlo por pantalla)")
    ap.add_argument('--nombre', help="nombre del problema dentro del PDDL")
    ap.add_argument('-v', '--validar', action='store_true', help="valida la configuración antes de traducirla")

    # "-i" solo sirve con "-n" y se puede usar de dos formas:
    # "-i" a secas (modo imposible al azar) o "-i MODO" (uno concreto, p. ej. "-i cintas"):
    ap.add_argument('-i', '--imposible', nargs='?', const=True, metavar='MODO',
                    help="genera un problema sin solución (solo con -n); MODO: capacidad o cintas, "
                         "o nada para uno al azar")
    a = ap.parse_args()

    if a.semilla is not None and a.config:
        ap.error("-s solo tiene sentido con -n")
    if a.imposible and a.config:
        ap.error("-i solo tiene sentido con -n")

    try:
        if a.nivel:
            # Importamos el generador solo aquí, así el traductor funciona sin él si usas -c:
            try:
                from generador import Generador
            except ImportError:
                sys.exit("Para usar -n hace falta 'generador.py' en la misma carpeta")

            # Si no nos dan semilla, elegimos una y la enseñamos para poder repetir el problema:
            semilla = a.semilla if a.semilla is not None else random.randrange(10**6)
            # 'a.imposible' es 'None' (no), 'True' (modo al azar) o el nombre del modo,
            # que es justo lo que espera 'Generador':
            cfg = Generador(a.nivel, imposible=a.imposible).generar(semilla=semilla)
            base = f"{a.nivel}_s{semilla}"
            # Lo que no es configuración va con "#" delante, que en el .txt es un comentario
            # y así no da el error de "sobran":
            comentario = f"# nivel = {a.nivel}\n# semilla = {semilla}\n"

            # Si es imposible, lo marcamos en el nombre del fichero y en el comentario para no
            # confundirlo con el problema normal de la misma semilla:
            if a.imposible:
                modo = 'azar' if a.imposible is True else a.imposible
                base += f"_imposible_{modo}"
                comentario += f"# imposible = {modo}\n"
            comentario += texto_config(cfg)
        else:
            cfg = leer_config(a.config)
            base = os.path.splitext(os.path.basename(a.config))[0]
            comentario = f"# configuración leída de {a.config}\n" + texto_config(cfg)

        # Por defecto el .pddl se llama como el nivel y la semilla, o como el .txt:
        salida = a.salida or f"{base}.pddl"

        # El nombre del problema no puede llevar caracteres raros, así que nos quedamos con letras,
        # números, "-" y "_":
        nombre = a.nombre or ''.join(ch if ch.isalnum() or ch in '-_' else '_' for ch in base)
        if not nombre[0].isalpha():
            nombre = 'p' + nombre

        avisos = guardar_pddl(cfg, salida, nombre, comentario, validar_cfg=a.validar)

    except ValueError as e:
        sys.exit(str(e))
    except OSError as e:
        # Fichero que no existe, carpeta sin permisos...:
        sys.exit(f"No se puede abrir o escribir el fichero: {e}")

    # Los mensajes van por "stderr" para no mezclarse con el PDDL si se saca por pantalla:
    if salida != '-':
        print(f"{salida} generado", file=sys.stderr)
    for aviso in avisos:
        print(f"  aviso: {aviso}", file=sys.stderr)


if __name__ == '__main__':
    main()