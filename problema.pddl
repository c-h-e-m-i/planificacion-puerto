(define (problem portInstance)
    (:domain port)
    (:objects   D1 D2 - dock
                S1 S2 S3 S4 S5 S6 - stack
                K1 K2 - crane
                T1 T2 - conveyor
                H0 H1 H2 H3 - height
                C1 C2 C5 C6 C8 C9 C10 C11 - normal
                C3 C4 C7 - goal
    )
    (:init 
        ;containers
        (available C7 D1)
        (available C1 D1)
        (available C10 D1)
        (available C11 D1)
        (available C8 D2)
        (available C2 D2)
        (available C6 D2)

        ;pilas
        (attached S1 D1)
        (attached S2 D1)
        (attached S3 D1)
        (attached S4 D2)
        (attached S5 D2)
        (attached S6 D2)

        (on C7 C1)
        (on C1 S1)

        (on C10 C9)
        (on C9 S2)

        (on C11 S3)

        (on C8 C4)
        (on C4 S4)

        (on C2 C3)
        (on C3 C5)
        (on C5 S5)

        (on C6 S6)

        (top C7 S1)
        (top C10 S2)
        (top C11 S3)
        (top C8 S4)
        (top C2 S5)
        (top C6 S6)

        ;gruas
        (located K1 D1)
        (located K2 D2)

        (emptyCrane K1)
        (emptyCrane K2)

        ;cintas transportadoras
        (direction T1 D1 D2)
        (direction T2 D2 D1)

        (emptyConveyor T1)
        (emptyConveyor T2)

        ;alturas
        (maxHeight D1 H3)
        (maxHeight D2 H3)

        (currentHeight S1 H2)
        (currentHeight S2 H2)
        (currentHeight S3 H1)
        (currentHeight S4 H2)
        (currentHeight S5 H3)
        (currentHeight S6 H1)

        (lower H0 H1)
        (lower H0 H2)
        (lower H0 H3)
        (lower H1 H2)
        (lower H1 H3)
        (lower H2 H3)

        (next H0 H1)
        (next H1 H2)
        (next H2 H3)
    )

    (:goal (and 
        (available C3 D1)
        (available C4 D1)
        (available C7 D1)
    ))
)