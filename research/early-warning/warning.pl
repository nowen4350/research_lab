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

% Under the new policy, Y flags and U other jobs are on time.
% X and S-X were on time before. Flipping just the difference among
% the unflagged jobs is sufficient for any such pair of totals.
affected(N, S, M, K, X, D) :-
    Rest is N - M,
    X in 0..M, Y in 0..M, U in 0..Rest,
    S-X #>= 0, S-X #=< Rest, abs(U-(S-X)) #=< K,
    D #= Y + U - S,
    labeling([], [X,Y,U]).

spill_emit :-
    forall((between(0,10,N), between(0,N,S), between(0,N,M),
            Rest is N-M, between(0,Rest,K)),
           (setof([X,D], affected(N,S,M,K,X,D), Pairs),
            format("[~d,~d,~d,~d,~w]~n", [N,S,M,K,Pairs]))).

% T short jobs of length one are on time. The priority job takes L.
% If it starts at I, only max(0,T-I-L) short jobs can finish after it.
vehicle(T, L, K, Save, I, D) :-
    I in 0..T,
    Short #= I + max(0,T-I-L),
    T - Short #=< K,
    Good #<==> (I + L #=< T),
    (Save == true -> (I #= T) #\/ Good ; true),
    D #= Short + Good - T,
    labeling([], [I]).

vehicle_emit :-
    forall((between(1,10,T), between(1,T,L), between(0,T,K)),
           (setof(D, I^vehicle(T,L,K,false,I,D), All),
            setof(D, I^vehicle(T,L,K,true,I,D), Saving),
            format("[~d,~d,~d,~w,~w]~n", [T,L,K,All,Saving]))).
