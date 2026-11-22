(define (domain port)
    (:requirements :strips :typing ::equality)
    (:types dock stack crane conveyor container height - object
            normal goal - container
    )

    (:predicates 
        ;containers
        (available ?x - container) ;todos los que sean top deben ser available, como aseguramos eso?
        (onDock ?x - container ?d - dock)

        ;sobre las pilas
        (attached ?x - stack ?y - dock)
        (on ?x - container ?y (either container stack));asegurar en qué pila está cada contenedor? (sería una buena opción separar los predicados?)
        (top ?x - (either container stack) ?y - stack) ;asegurar que x no es un stack diferente de y (se podría quitar y directamente?)
        
        ;sobre la grua
        (located ?x - crane ?y - dock)
        (emptyCrane ?x - crane)
        (holding ?x - crane ?y - container)
        
        ;cintas transportadoras
        (direction ?x - conveyor ?y ?z - dock) ;sentido de transporte de la cinta
        (emptyConveyor ?x - conveyor)
        (transporting ?x - container ?y- conveyor)

        ;alturas
        (maxHeight ?x - dock ?y - height)
        (actualHeight ?x - stack ?y - height)
        (lower ?x ?y - height);no tienen por qué seguir el orden
        (next ?x ?y - height);como aseguramos el orden
    )

    (:action unstack
            :parameters (?k - crane ?c - container ?s - stack ?d - dock ?h1 ?h2 - height ?x (either container stack))
            :precondition (and
                (located ?k ?d)
                (attached ?s ?d)
                (onDock ?c ?d)
                (onDock ?x ?d)
                (emptyCrane ?k)
                (top ?c ?s)
                (on ?c ?x)
                (available ?c)
                (actualHeight ?s ?n2)
                (next ?n1 ?n2)
            )
            :effect (and
                (not (emptyCrane ?k))
                (holding ?k ?c)
                (not (on ?c ?x))
                (not (top ?c ?s))
                (top ?x ?s)
                (available ?x);si x es stack da problemas
                (not (onDock ?c ?d))
                (not (actualHeight ?s ?n2))
                (actualHeight ?s ?n1)
            )
    )

    ;como comprobamos que pertenecen al mismo tipo? hacemos dos operadores, uno por cada tipo?
    (:action stack-different
            :parameters (?k - crane ?c - container ?s - stack ?d - dock ?h1 ?h2 - height ?x (either container stack))
            :precondition (and
                (located ?k ?d)
                (attached ?s ?d)
                ()
                ()
            )
            :effect (and
                ()
            )
    )

)