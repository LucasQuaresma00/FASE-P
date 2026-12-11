:- encoding(utf8).
/*  energia.pl -- Planejamento de consumo na Tarifa Branca com Prolog + CLP(FD).

    PROBLEMA: dados os aparelhos de uma casa (potência, duração, janela de horário permitida),
    um limite de potência e as tarifas da Tarifa Branca, a que HORA ligar cada aparelho para
    pagar o menos possível?

    Este arquivo é o modelo inteiro (sem JSON, sem interface). Ele se lê de cima para baixo:

        1. FATOS       o cenário é uma base de conhecimento
        2. CUSTO       regras comuns de Prolog: posto tarifário -> preço -> custo
        3. RESTRIÇÕES  CLP(FD): o coração do projeto
        4. OTIMIZAÇÃO  labeling com minimização
        5. VALIDAÇÃO   viola/2: o que torna uma programação inválida (backtracking)
        6. DIAGNÓSTICO por que não existe solução

    Uso no terminal (sem Python):
        ?- [energia, demo].
        ?- plano(Prog, Custo).
*/

:- use_module(library(clpfd)).

% =====================================================================
% 1. FATOS
% =====================================================================
% Tempo: 1 dia = 48 "slots" de 30 min (slot 0 = 00:00-00:30, slot 47 = 23:30-24:00).
% Tudo é inteiro, porque o CLP(FD) só trabalha com inteiros:
%   potência em watts; preço em 1e-5 R$/kWh (0,84514 R$/kWh = 84514, como na ANEEL).

:- dynamic aparelho/6, fixo/2, limite/1, incompativel/2, precede/2,
           tarifa/2, faixa/3, habitual/2.

% aparelho(Id, Nome, PotW, DurSlots, JanelaIni, JanelaFim)   janela = [Ini, Fim) em slots
% fixo(Id, PotW)             carga contínua que não se programa (ex.: geladeira)
% limite(PotW)               potência máxima simultânea da casa (opcional)
% incompativel(A, B)         A e B não podem funcionar ao mesmo tempo
% precede(A, B)              A precisa TERMINAR antes de B começar (lavar antes de secar)
% tarifa(Posto, Preco)       Posto = fora_ponta | intermediario | ponta
% faixa(Posto, Ini, Fim)     slots de ponta/intermediário; o que sobra é fora de ponta
% habitual(Id, Slot)         horário em que a pessoa liga hoje (para comparar)

limpa :-
    forall(member(F, [aparelho(_,_,_,_,_,_), fixo(_,_), limite(_), incompativel(_,_),
                      precede(_,_), tarifa(_,_), faixa(_,_,_), habitual(_,_)]),
           retractall(F)).

slot(S) :- between(0, 47, S).

% =====================================================================
% 2. CUSTO  (regras comuns de Prolog)
% =====================================================================
% Em que posto tarifário está um slot?
posto(Slot, Posto) :-
    (   faixa(P, Ini, Fim), Slot >= Ini, Slot < Fim
    ->  Posto = P
    ;   Posto = fora_ponta ).

preco(Slot, Preco) :-
    posto(Slot, Posto),
    tarifa(Posto, Preco).

% custo(+PotW, +DurSlots, +Inicio, -Custo): soma potência x preço dos slots ocupados.
custo(P, D, S, Custo) :-
    Fim is S + D - 1,
    findall(C, ( between(S, Fim, Sl), preco(Sl, Pr), C is P * Pr ), Cs),
    sum_list(Cs, Custo).

% Conversão para reais. 1 W em 1 slot = 0,0005 kWh; preço em 1e-5 R$/kWh
% => 1 unidade de custo = 5e-9 R$ => R$ = custo / 2e8.
rs(Interno, Reais) :- Reais is Interno / 200000000.0.

% Memória de cálculo: uma linha por posto atravessado pelo aparelho.
por_posto(D, S, Linhas) :-
    Fim is S + D - 1,
    findall(linha(Posto, N, Preco),
            ( member(Posto, [fora_ponta, intermediario, ponta]),
              aggregate_all(count, ( between(S, Fim, Sl), posto(Sl, Posto) ), N),
              N > 0,
              tarifa(Posto, Preco) ),
            Linhas).

% Cargas fixas: só somam potência e custo.
fixo_total(W) :- findall(P, fixo(_, P), Ps), sum_list(Ps, W).

custo_fixo(Custo) :-
    fixo_total(W),
    findall(C, ( slot(Sl), preco(Sl, Pr), C is W * Pr ), Cs),
    sum_list(Cs, Custo).

% Dados do problema, tirados dos fatos.
tarefas(Ts) :-
    findall(aparelho(I,N,P,D,Lo,Hi), aparelho(I,N,P,D,Lo,Hi), L),
    sort(L, Ts).                                  % ordem canônica, por Id

% Limite que sobra para os programáveis (limite - cargas fixas); `nenhum` se não há limite.
limite_efetivo(L) :-
    (   limite(W) -> fixo_total(F), L is W - F ; L = nenhum ).

relacoes(Rel) :-
    findall(R, (   incompativel(A, B), R = inc(A, B)
               ;   precede(A, B),      R = prec(A, B) ), Rel).

% =====================================================================
% 3. RESTRIÇÕES  (CLP(FD))
% =====================================================================
% Cada aparelho vira UMA variável: S = slot em que ele liga.
%   * janela de horário   -> domínio de S            S in Lo..(Hi-D)
%   * duração             -> ocupa [S, S+D) sem interrupção
%   * custo               -> element/3 liga S ao custo daquele horário
%   * potência            -> cumulative/2 (limite - cargas fixas)
%   * incompatibilidade   -> SA+DA #=< SB  #\/  SB+DB #=< SA   (a ordem é livre)
%   * precedência         -> SA+DA #=< SB                      (a ordem é fixa)

% modelo(+Tarefas, +Limite, +Relacoes, -Starts, -Custo)
modelo(Ts, L, Rel, Ss, Custo) :-
    maplist(variavel, Ts, Vs, Tasks, Custos),
    limite_de_potencia(L, Tasks),
    maplist(posta_relacao(Vs), Rel),
    maplist(arg(2), Vs, Ss),
    sum(Custos, #=, Custo).

variavel(aparelho(Id,_,P,D,Lo,Hi), v(Id,S,D), task(S,D,E,P,Id), Custo) :-
    Max is Hi - D,
    Lo =< Max,                                     % a janela comporta a duração
    S in Lo..Max,
    E #= S + D,
    findall(C, ( between(Lo, Max, Sx), custo(P, D, Sx, C) ), Tabela),
    Idx #= S - Lo + 1,
    element(Idx, Tabela, Custo).

limite_de_potencia(nenhum, _) :- !.
limite_de_potencia(L, Tasks) :-
    L >= 0,
    cumulative(Tasks, [limit(L)]).

posta_relacao(Vs, R) :- relacao(R, Vs).

relacao(inc(A, B), Vs) :-
    memberchk(v(A,SA,DA), Vs), memberchk(v(B,SB,DB), Vs),
    SA + DA #=< SB #\/ SB + DB #=< SA.
relacao(prec(A, B), Vs) :-
    memberchk(v(A,SA,DA), Vs), memberchk(v(B,SB,_), Vs),
    SA + DA #=< SB.

% =====================================================================
% 4. OTIMIZAÇÃO
% =====================================================================
% labeling([min(Custo)]) faz branch & bound: o primeiro resultado é o de MENOR custo.
% Falhar aqui significa "não existe programação válida".
otimiza(Ts, L, Rel, Prog, Custo) :-
    modelo(Ts, L, Rel, Ss, Custo),
    once(labeling([ff, min(Custo)], Ss)),
    maplist(inicio, Ts, Ss, Prog).

inicio(aparelho(Id,_,_,_,_,_), S, inicio(Id, S)).

% Atalho para usar no terminal com os fatos já carregados.
plano(Prog, Custo) :-
    tarefas(Ts), relacoes(Rel), limite_efetivo(L),
    otimiza(Ts, L, Rel, Prog, Custo).

% =====================================================================
% 5. VALIDAÇÃO  (Prog = lista de inicio(Id, Slot))
% =====================================================================
potencia(Prog, Slot, W) :-
    findall(P, ( member(inicio(Id,S), Prog), aparelho(Id,_,P,D,_,_),
                 Slot >= S, Slot < S + D ), Ps),
    fixo_total(F),
    sum_list([F|Ps], W).

curva(Prog, Curva) :-
    findall(W, ( slot(Sl), potencia(Prog, Sl, W) ), Curva).

custo_programacao(Prog, Custo) :-
    findall(C, ( member(inicio(Id,S), Prog), aparelho(Id,_,P,D,_,_), custo(P, D, S, C) ), Cs),
    sum_list(Cs, Custo).

horario(Prog, Id, S, D) :-
    member(inicio(Id,S), Prog),
    aparelho(Id, _, _, D, _, _).

% viola(+Prog, -Motivo): cada solução de backtracking é UMA violação.
viola(Prog, falta_horario(Id)) :-
    aparelho(Id, _, _, _, _, _),
    \+ memberchk(inicio(Id,_), Prog).
viola(Prog, fora_da_janela(Id, S)) :-
    member(inicio(Id,S), Prog),
    aparelho(Id, _, _, D, Lo, Hi),
    ( S < Lo ; S + D > Hi ).
viola(Prog, potencia_excedida(Slot, W, L)) :-
    limite(L),
    slot(Slot),
    potencia(Prog, Slot, W),
    W > L.
viola(Prog, incompativeis(A, B)) :-
    incompativel(A, B),
    horario(Prog, A, SA, DA), horario(Prog, B, SB, DB),
    \+ ( SA + DA =< SB ; SB + DB =< SA ).
viola(Prog, precedencia(A, B)) :-
    precede(A, B),
    horario(Prog, A, SA, DA), horario(Prog, B, SB, _),
    SA + DA > SB.

% Programação habitual: só existe se TODOS os aparelhos têm horário habitual.
programacao_habitual(Prog) :-
    tarefas(Ts), Ts \== [],
    forall(member(aparelho(Id,_,_,_,_,_), Ts), habitual(Id, _)),
    findall(inicio(Id,S), habitual(Id, S), L),
    sort(L, Prog).

% =====================================================================
% 6. DIAGNÓSTICO  (quando otimiza/5 falha)
% =====================================================================
% factivel/3: existe alguma programação válida? (sem se importar com o custo)
factivel(Ts, L, Rel) :-
    \+ \+ ( modelo(Ts, L, Rel, Ss, _), once(labeling([ff], Ss)) ).

% causas(+Ts, +L, -Causas): motivos que se enxergam direto nos dados.
causas(Ts, L, Cs) :-
    findall(C, (   L \== nenhum, L < 0, C = carga_fixa_excede_limite
               ;   member(aparelho(Id,_,_,D,Lo,Hi), Ts), Hi - Lo < D, C = janela_menor_que_duracao(Id)
               ;   L \== nenhum, L >= 0, member(aparelho(Id,_,P,_,_,_), Ts), P > L,
                   C = potencia_acima_do_limite(Id, P, L) ), Cs).

% relaxamento(-R): "se esta restrição fosse retirada, haveria solução".
% (retira-se UMA família de restrições por vez e testa-se de novo)
relaxamento(Ts, L, Rel, limite_de_potencia) :-
    L \== nenhum, factivel(Ts, nenhum, Rel).
relaxamento(Ts, L, Rel, incompatibilidades) :-
    memberchk(inc(_,_), Rel),
    exclude([R]>>(R = inc(_,_)), Rel, Sem), factivel(Ts, L, Sem).
relaxamento(Ts, L, Rel, precedencias) :-
    memberchk(prec(_,_), Rel),
    exclude([R]>>(R = prec(_,_)), Rel, Sem), factivel(Ts, L, Sem).

diagnostico(Ts, L, Rel, Causas, Relaxamentos) :-
    causas(Ts, L, Causas),
    findall(R, relaxamento(Ts, L, Rel, R), Relaxamentos).
