import copy
import random


class Generador:
    # Niveles de dificultad:
    NIVELES = {
        'trivial': dict(min_muelles=1, max_muelles=1, max_pilas=3, max_gruas=1, min_altura=2, max_altura=4,
                      prob_grua_extra=0, max_objetivos=3, max_muelles_con_obj=1,
                      prob_cinta_extra=1, sin_cintas_repetidas=True),
        'facil': dict(min_muelles=2, max_muelles=2, max_pilas=3, max_gruas=1, min_altura=2, max_altura=4,
                      prob_grua_extra=0, max_objetivos=3, max_muelles_con_obj=1,
                      prob_cinta_extra=1, sin_cintas_repetidas=True),
        'normal': dict(min_muelles=2, max_muelles=3, max_pilas=4, max_gruas=1, min_altura=2, max_altura=4,
                       prob_grua_extra=0, max_objetivos=5, max_muelles_con_obj=2,
                       prob_cinta_extra=1, sin_cintas_repetidas=True),
        'dificil': dict(min_muelles=3, max_muelles=5, max_pilas=6, max_gruas=3, min_altura=2,
                        max_altura=6, prob_grua_extra=0.3, max_objetivos=8, max_muelles_con_obj=5,
                        prob_cinta_extra=0.15, sin_cintas_repetidas=False),
    }

    # Formas de estropear una configuración para que no tenga solución:
    MODOS_IMPOSIBLES = ('capacidad', 'cintas')

    def __init__(self, nivel='facil', imposible=None,  **ajustes):
        if nivel not in self.NIVELES:
            raise ValueError(f"Nivel desconocido. Usa uno de: {', '.join(self.NIVELES)}")
        if imposible not in (None, True) + self.MODOS_IMPOSIBLES:
            raise ValueError(f"'imposible' tiene que ser None, True o uno de: {', '.join(self.MODOS_IMPOSIBLES)}")
        
        self.params = {**self.NIVELES[nivel], **ajustes}
        self.imposible = imposible

    @staticmethod
    def generar_cintas(rng, n_muelles, prob_cinta_extra=0.15, sin_repetidas=True):
        if n_muelles == 1:
            return []

        # Creamos un ciclo de orden aleatorio por todos los muelles:
        orden = rng.sample(range(n_muelles), n_muelles)
        cintas = [(orden[k], orden[(k + 1) % n_muelles]) for k in range(n_muelles)]

        # Cintas extra: cada par de muelles (a, b) puede recibir una más.
        # Si ya existía, queda una segunda cinta igual (lo cual está permitido):
        for a in range(n_muelles):
            for b in range(n_muelles):
                if a != b and rng.random() < prob_cinta_extra:
                    if not sin_repetidas or (a, b) not in cintas:
                        cintas.append((a, b))

        return cintas

    @classmethod
    def generar_config(cls, semilla=None, min_muelles=2, max_muelles=3, max_pilas=4, max_gruas=1,
                       min_altura=2, max_altura=4, prob_grua_extra=0, max_objetivos=5, max_muelles_con_obj=2,
                       prob_cinta_extra=1, sin_cintas_repetidas=True):
        # Generador aleatorio:
        rng = random.Random(semilla)

        # Número de muelles:
        n_muelles = rng.randint(min_muelles, max_muelles)

        # Pilas por muelle:
        pilas = [rng.randint(1, max_pilas) for _ in range(n_muelles)]

        # Alturas máximas por muelle:
        alturas_max = [rng.randint(min_altura, max_altura) for _ in range(n_muelles)]

        # Grúas por muelle (hace 1 intento independiente de probabilidad 'prob_grua_extra'
        # por cada grúa adicional):
        gruas = [1 + sum(rng.random() < prob_grua_extra
                         for _ in range(max_gruas - 1)) for _ in range(n_muelles)]

        # Contenedores en cada pila:
        cont = []
        for m in range(n_muelles):
            muelle = [rng.randint(0, alturas_max[m]) for _ in range(pilas[m])]
            cont.append(muelle)

        # > Si no ha salido ningún contenedor, se pone uno en una pila aleatoria:
        if sum(sum(t) for t in cont) == 0:
            muelle = rng.randrange(len(cont))
            cont[muelle][rng.randrange(len(cont[muelle]))] = 1

        # Contenedores objetivo por pila:
        # > Elegimos los 'muelles_con_obj <= max_muelles_con_obj' muelles que tendrán contenedores objetivo
        # (de entre los que tenían de base al menos 1 contenedor):
        con_contenedores = [m for m in range(n_muelles) if sum(cont[m]) > 0]
        muelles_con_obj = min(rng.randint(1, max_muelles_con_obj), len(con_contenedores))
        muelles_elegidos = rng.sample(con_contenedores, muelles_con_obj)

        # > Sacamos todas las posiciones posibles (pila, posición) (empezando por 0 si está en la base)
        # de contenedores objetivo en los muelles elegidos:
        posiciones = [(m, i, p)
                      for m in muelles_elegidos       # Cada muelle elegido
                      for i, c in enumerate(cont[m])  # Cada pila del muelle
                      for p in range(c)]              # Cada posición en esa pila

        # > Escogemos 'n_obj <= max_objetivos' contenedores distintos dentro de 'posiciones':
        n_obj = min(rng.randint(1, max_objetivos), len(posiciones))
        elegidas = rng.sample(posiciones, n_obj)

        # > A cada contenedor objetivo le asignamos un muelle de destino al azar,
        # solo entre los que aún tienen sitio para otro objetivo:
        capacidades = [pilas[d] * alturas_max[d] for d in range(n_muelles)]
        posiciones_elegidas = []
        for m, i, p in elegidas:
            libres = [d for d in range(n_muelles) if capacidades[d] > 0]
            d = rng.choice(libres)
            capacidades[d] -= 1
            posiciones_elegidas.append((m, i, p, d))

        # Cintas entre muelles:
        cintas = cls.generar_cintas(rng, n_muelles, prob_cinta_extra, sin_cintas_repetidas)

        return dict(n_muelles=n_muelles, pilas=pilas, alturas_max=alturas_max,
                    gruas=gruas, contenedores=cont, contenedores_obj=posiciones_elegidas, cintas=cintas)

    @classmethod
    def hacer_imposible(cls, cfg, rng, modo=True):
        """Modifica una copia de 'cfg' para que el problema no tenga solución."""
        # Sacamos cada campo con el mismo nombre que en 'generar_config' (copiando las listas
        # para no tocar la configuración original):
        cfg = copy.deepcopy(cfg)
        n_muelles = cfg['n_muelles']
        pilas = cfg['pilas']
        alturas_max = cfg['alturas_max']
        cont = cfg['contenedores']
        posiciones_elegidas = cfg['contenedores_obj']
        cintas = cfg['cintas']

        # Si solo tenemos un muelle, no se puede estropear la configuración:
        if n_muelles <= 1:
            raise ValueError("Con un solo muelle no se puede generar un problema imposible")

        # Con 'modo=True' elegimos uno de los modos al azar:
        if modo is True:
            modo = rng.choice(cls.MODOS_IMPOSIBLES)

        # "capacidad": mandamos a un muelle un objetivo más de los que le caben.
        # Solo se puede si hay contenedores suficientes; si no, pasamos a "cintas":
        if modo == 'capacidad':
            capacidades = [pilas[d] * alturas_max[d] for d in range(n_muelles)]

            # Sacamos todas las posiciones de TODOS los contenedores del puerto (objetivos o no):
            posiciones = [(m, i, p)
                          for m in range(n_muelles)       # Cada muelle
                          for i, c in enumerate(cont[m])  # Cada pila del muelle
                          for p in range(c)]              # Cada posición en esa pila

            # Buscamos si hay muelles con menos capacidad que el total de contenedores:
            libres = [d for d in range(n_muelles) if capacidades[d] < len(posiciones)]

            # Si los hay, escogemos uno aleatorio y le plantamos tantos contenedores objetivo como
            # su capacidad + 1 (es decir, vamos a ignorar cuántos contenedores objetivo había en la
            # configuración original).
            if libres:
                d = rng.choice(libres)
                elegidas = rng.sample(posiciones, capacidades[d] + 1)
                posiciones_elegidas = [(m, i, p, d) for m, i, p in elegidas]

            # Si no hay ningún muelle con menor capacidad que el total de contenedores del puerto,
            # pasamos al modo 'cintas':
            else:
                modo = 'cintas'

        # "cintas": cogemos un objetivo y quitamos todas las cintas que salen de su muelle,
        # así nunca puede salir de allí.
        # Si su destino era su propio muelle, se lo cambiamos por otro para que tenga que salir:
        if modo == 'cintas':
            # Elegimos un contenedor objetivo al azar:
            k = rng.randrange(len(posiciones_elegidas))
            m, i, p, d = posiciones_elegidas[k]

            # Si su muelle origen es igual al de destino...
            if m == d:
                # Elegimos otro muelle de destino y se lo asociamos:
                d = rng.choice([x for x in range(n_muelles) if x != m])
                posiciones_elegidas[k] = (m, i, p, d)

            # Quitamos todas las cintas que salen del muelle origen:
            cintas = [(a, b) for a, b in cintas if a != m]

        # Devolvemos el diccionario con la nueva configuración:
        return dict(n_muelles=n_muelles, pilas=pilas, alturas_max=alturas_max,
                    gruas=cfg['gruas'], contenedores=cont, contenedores_obj=posiciones_elegidas,
                    cintas=cintas)

    def generar(self, semilla=None):
        cfg = self.generar_config(semilla, **self.params)

        # Si toca imposible, estropeamos la configuración ya generada:
        if self.imposible:
            rng = random.Random(semilla)
            cfg = self.hacer_imposible(cfg, rng, self.imposible)
        return cfg


if __name__ == '__main__':
    gen = Generador('normal')
    cfg = gen.generar(semilla=7)
    for clave, valor in cfg.items():
        print(f"{clave} = {valor}")