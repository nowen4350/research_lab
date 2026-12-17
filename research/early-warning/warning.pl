% Enumerate all feasible aggregate counts. Inputs n, s, m are ground integers.
:- use_module(library(clpfd)).

world(N, S, M, X, Y, D) :-
    between(0, N, S),
    between(0, N, M),
    X in 0..M,
    Y in 0..M,
    S - X #>= 0,
    S - X #=< N - M,
    D #= (S - X + Y) - S,
    labeling([], [X,Y]).

effects(N, S, M, Values) :-
    setof(D, X^Y^world(N,S,M,X,Y,D), Values).

known_overlap(N, S, M, X, Values) :-
    setof(D, Y^world(N,S,M,X,Y,D), Values).

demo :-
    effects(10,7,4,All),
    known_overlap(10,7,4,2,Linked),
    format("Unknown overlap ~w~nObserved overlap of two ~w~n", [All, Linked]).

% One row per (n,s,m) for comparison with independent enumeration in check.py.
emit :-
    forall((between(0, 10, N), between(0, N, S), between(0, N, M)),
           (effects(N,S,M,Ds), format("[~d,~d,~d,~w]~n", [N,S,M,Ds]))).

% Counts in the reports follow the same four mutually exclusive site categories.
% Enumerate aggregate allocations only, never record-level matches.
within_both(A, B, K) :-
    K #>= 0, K #=< A, K #=< B.

reuse(A, B, Total, Counts) :-
    maplist(within_both, A, B, Counts),
    sum(Counts, #=, Total),
    labeling([], Counts).

reference(15, [24,12,12,8]).
reference(16, [0,89,0,0]).

cohorts :-
    forall(reference(Ref, Earlier),
           (findall(K, reuse([74,35,30,28], Earlier, 53, K), Ks),
            format("[~d,~w]~n", [Ref,Ks]))).
