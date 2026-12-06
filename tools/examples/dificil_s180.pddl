; # nivel = dificil
; # semilla = 180
; n_muelles = 3,
; pilas = [1, 6, 1],
; alturas_max = [6, 4, 2],
; gruas = [1, 2, 3],
; contenedores = [[1], [0, 1, 3, 4, 3, 0], [1]],
; contenedores_obj = [(1, 3, 0, 2)],  # (muelle_origen, pila, altura, muelle_destino)
; cintas = [(1, 2), (2, 0), (0, 1), (1, 0), (2, 1)],
(define (problem dificil_s180)
    (:domain port)
    (:objects
        D1 D2 D3 - dock
        S1 S2 S3 S4 S5 S6 S7 S8 - stack
        K1 K2 K3 K4 K5 K6 - crane
        T1 T2 T3 T4 T5 - conveyor
        H0 H1 H2 H3 H4 H5 H6 - height
        C1 C2 C3 C4 C5 C7 C8 C9 C10 C11 C12 C13 - normal
        C6 - goal
    )
    (:init
        ;pilas
        (attached S1 D1) (attached S2 D2) (attached S3 D2) (attached S4 D2) (attached S5 D2) (attached S6 D2) (attached S7 D2) (attached S8 D3)
        (on C1 S1) (top C1 S1)
        (top S2 S2)
        (on C2 S3) (top C2 S3)
        (on C3 S4) (on C4 C3) (on C5 C4) (top C5 S4)
        (on C6 S5) (on C7 C6) (on C8 C7) (on C9 C8) (top C9 S5)
        (on C10 S6) (on C11 C10) (on C12 C11) (top C12 S6)
        (top S7 S7)
        (on C13 S8) (top C13 S8)

        ;gruas
        (located K1 D1) (located K2 D2) (located K3 D2) (located K4 D3) (located K5 D3) (located K6 D3)
        (emptyCrane K1) (emptyCrane K2) (emptyCrane K3) (emptyCrane K4) (emptyCrane K5) (emptyCrane K6)

        ;cintas transportadoras
        (direction T1 D2 D3) (direction T2 D3 D1) (direction T3 D1 D2) (direction T4 D2 D1) (direction T5 D3 D2)
        (emptyConveyor T1) (emptyConveyor T2) (emptyConveyor T3) (emptyConveyor T4) (emptyConveyor T5)

        ;alturas
        (maxHeight D1 H6) (maxHeight D2 H4) (maxHeight D3 H2)
        (currentHeight S1 H1) (currentHeight S2 H0) (currentHeight S3 H1) (currentHeight S4 H3) (currentHeight S5 H4) (currentHeight S6 H3) (currentHeight S7 H0) (currentHeight S8 H1)
        (lower H0 H1) (lower H0 H2) (lower H0 H3) (lower H0 H4) (lower H0 H5) (lower H0 H6) (lower H1 H2) (lower H1 H3) (lower H1 H4) (lower H1 H5) (lower H1 H6) (lower H2 H3) (lower H2 H4) (lower H2 H5) (lower H2 H6) (lower H3 H4) (lower H3 H5) (lower H3 H6) (lower H4 H5) (lower H4 H6) (lower H5 H6)
        (next H0 H1) (next H1 H2) (next H2 H3) (next H3 H4) (next H4 H5) (next H5 H6)
    )
    (:goal (and
        (available C6 D3)
    ))
)
