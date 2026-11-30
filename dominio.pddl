(define (domain port)
    (:requirements :strips :typing :equality)
    (:types dock stack crane conveyor container height - object
            normal goal - container
    )

    (:predicates 
        ;containers
        (available ?x - (either container stack) ?y - dock) 

        ;sobre las pilas
        (attached ?x - stack ?y - dock)
        (on ?x - container ?y - (either container stack));asegurar en qué pila está cada contenedor? (sería una buena opción separar los predicados?)
        (top ?x - (either container stack) ?y - stack) ;asegurar que x no es un stack diferente de y (se podría quitar y directamente?)
        
        ;sobre la grua
        (located ?x - crane ?y - dock)
        (emptyCrane ?x - crane)
        (holding ?x - crane ?y - container)
        
        ;cintas transportadoras
        (direction ?x - conveyor ?y ?z - dock) ;sentido de transporte de la cinta
        (emptyConveyor ?x - conveyor)
        (transporting ?x - conveyor ?y - container)

        ;alturas
        (maxHeight ?x - dock ?y - height)
        (currentHeight ?x - stack ?y - height)
        (lower ?x ?y - height);no tienen por qué seguir el orden
        (next ?x ?y - height);como aseguramos el orden
    )

    (:action unstack-normal
        :parameters (?k - crane ?c - normal ?s - stack ?d - dock ?h1 ?h2 - height ?x - (either container stack))
        :precondition (and
            (located ?k ?d)
            (attached ?s ?d)
            (emptyCrane ?k)
            (available ?c ?d)
            (top ?c ?s)
            (on ?c ?x)
            (currentHeight ?s ?h2)
            (next ?h1 ?h2)
        )
        :effect (and
            (not (emptyCrane ?k))
            (holding ?k ?c)
            (not (available ?c ?d))
            (not (top ?c ?s))
            (not (on ?c ?x))
            (top ?x ?s)
            (available ?x ?d)
            (not (currentHeight ?s ?h2))
            (currentHeight ?s ?h1)
        )
    )

    (:action unstack-goal
        :parameters (?k - crane ?c - goal ?s - stack ?d - dock ?h1 ?h2 - height ?x - (either container stack))
        :precondition (and
            (located ?k ?d)
            (attached ?s ?d)
            (emptyCrane ?k)
            (available ?c ?d)
            (top ?c ?s)
            (on ?c ?x)
            (currentHeight ?s ?h2)
            (next ?h1 ?h2)
        )
        :effect (and
            (not (emptyCrane ?k))
            (holding ?k ?c)
            (not (available ?c ?d))
            (not (top ?c ?s))
            (not (on ?c ?x))
            (top ?x ?s)
            (not (currentHeight ?s ?h2))
            (currentHeight ?s ?h1)
        )
    )

    (:action stack-normal
        :parameters (?k - crane ?c - normal ?s - stack ?d - dock ?h ?h1 ?h2 - height ?x - (either container stack))
        :precondition (and
            (located ?k ?d)
            (attached ?s ?d)
            (holding ?k ?c)
            (available ?x ?d)
            (top ?x ?s)
            (currentHeight ?s ?h1)
            (maxHeight ?d ?h)
            (lower ?h1 ?h)
            (next ?h1 ?h2)
        )
        :effect (and
            (not (holding ?k ?c))
            (emptyCrane ?k)
            (not (available ?x ?d))
            (not (top ?x ?s))
            (available ?c ?d)
            (top ?c ?s)
            (on ?c ?x)
            (not (currentHeight ?s ?h1))
            (currentHeight ?s ?h2)
        )
    )

    (:action stack-goal
        :parameters (?k - crane ?c - goal ?s - stack ?d - dock ?h ?h1 ?h2 - height ?x - (either container stack))
        :precondition (and
            (located ?k ?d)
            (attached ?s ?d)
            (holding ?k ?c)
            (available ?x ?d)
            (top ?x ?s)
            (currentHeight ?s ?h1)
            (maxHeight ?d ?h)
            (lower ?h1 ?h)
            (next ?h1 ?h2)
        )
        :effect (and
            (not (holding ?k ?c))
            (emptyCrane ?k)
            (not (top ?x ?s))
            (available ?c ?d)
            (top ?c ?s)
            (on ?c ?x)
            (not (currentHeight ?s ?h1))
            (currentHeight ?s ?h2)
        )
    )

    (:action unload
        :parameters (?k - crane ?c - container ?t - conveyor ?d1 ?d2 - dock)
        :precondition (and
            (located ?k ?d1)
            (direction ?t ?d1 ?d2)
            (holding ?k ?c)
            (emptyConveyor ?t)
        )
        :effect (and
            (not (emptyConveyor ?t))
            (not (holding ?k ?c))
            (emptyCrane ?k)
            (transporting ?t ?c)
        )
    )

    (:action load
        :parameters (?k - crane ?c - container ?t - conveyor ?d1 ?d2 - dock)
        :precondition (and
            (located ?k ?d2)
            (direction ?t ?d1 ?d2)
            (transporting ?t ?c)
            (emptyCrane ?k)
        )
        :effect (and
            (not (emptyCrane ?k))
            (not (transporting ?t ?c))
            (emptyConveyor ?t)
            (holding ?k ?c)
        )
    )
)