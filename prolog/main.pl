:- encoding(utf8).
/*  main.pl -- Ponte JSON: lê o cenário no stdin, escreve o resultado no stdout.

        swipl -q -s prolog/main.pl -g main -t halt < cenarios/demo.json

    Só faz três coisas: (1) JSON -> fatos (carrega/1), (2) chama energia.pl,
    (3) fatos/termos -> JSON. Nenhuma decisão de planejamento acontece fora de energia.pl.
*/

:- use_module(library(http/json)).
:- use_module(library(apply)).
:- use_module(library(lists)).
:- use_module(library(yall)).
:- use_module(library(aggregate)).

:- ensure_loaded(energia).

main :-
    set_stream(user_input,  encoding(utf8)),
    set_stream(user_output, encoding(utf8)),
    catch(( json_read_dict(user_input, Req, [value_string_as(atom)]),
            executa(Req, Resp) ),
          E, resposta_erro(E, Resp)),
    json_write_dict(user_output, Resp, [width(0)]),
    nl.

resposta_erro(erro_entrada(Msg), _{status: erro, mensagem: Msg}) :- !.
resposta_erro(E, _{status: erro, mensagem: Msg}) :-
    format(atom(Msg), 'erro interno: ~q', [E]).

executa(Req, Resp) :-
    carrega(Req),
    tarefas(Ts), relacoes(Rel), limite_efetivo(L),
    statistics(inferences, I0), statistics(cputime, T0),
    (   otimiza(Ts, L, Rel, Prog, Custo) -> R = ok(Prog, Custo) ; R = infactivel ),
    statistics(inferences, I1), statistics(cputime, T1),
    Inf is I1 - I0, Ms is round((T1 - T0) * 1000),
    Stats = _{inferencias: Inf, tempo_ms: Ms},
    (   R = ok(Prog, Custo)
    ->  resposta_ok(Prog, Custo, Stats, Resp)
    ;   diagnostico(Ts, L, Rel, Causas, Relax),
        maplist(termo_json, Causas, CJ),
        Resp = _{status: infactivel, causas: CJ, relaxamentos: Relax, estatisticas: Stats}
    ).

% =====================================================================
% JSON -> FATOS
% =====================================================================
erro(Fmt, Args) :- format(atom(M), Fmt, Args), throw(erro_entrada(M)).

opt(Dict, Key, Def, V) :- ( get_dict(Key, Dict, V0), V0 \== null -> V = V0 ; V = Def ).

% minutos -> slot, exigindo múltiplo de 30 (nada é arredondado em silêncio)
slot_de(Min, Que, Slot) :-
    (   integer(Min), Min >= 0, Min =< 1440, 0 =:= Min mod 30
    ->  Slot is Min // 30
    ;   erro('~w deve ser múltiplo de 30 min entre 0 e 1440 (recebido ~w)', [Que, Min]) ).

carrega(Req) :-
    limpa,
    opt(Req, tarifa, _{}, T),
    forall(member(Posto, [fora_ponta, intermediario, ponta]),
           (   get_dict(Posto, T, V), number(V), V >= 0
           ->  Preco is round(V * 100000),
               (   abs(V * 100000 - Preco) < 1.0e-6
               ->  assertz(tarifa(Posto, Preco))
               ;   erro('tarifa.~w deve ter no máximo 5 casas decimais (recebido ~w)', [Posto, V]) )
           ;   erro('tarifa.~w ausente ou inválida', [Posto]) )),
    forall(member(F, T.get(faixas, [])), carrega_faixa(F)),
    (   opt(Req, limite_potencia_w, null, Lim), Lim \== null
    ->  (   number(Lim), Lim > 0, Lim =:= round(Lim) -> true
        ;   erro('limite_potencia_w deve ser um inteiro positivo', []) ),
        assertz(limite(Lim))
    ;   true ),
    forall(member(E, Req.get(equipamentos, [])), carrega_equipamento(E)),
    forall(member(X, Req.get(incompativeis, [])), carrega_par(incompativel, X)),
    forall(member(X, Req.get(precedencias, [])),  carrega_par(precede, X)).

carrega_faixa(F) :-
    (   get_dict(posto, F, Posto), memberchk(Posto, [ponta, intermediario]) -> true
    ;   erro('faixa: posto deve ser ponta ou intermediario', []) ),
    slot_de(F.get(ini_min, -1), 'faixa.ini_min', Ini),
    slot_de(F.get(fim_min, -1), 'faixa.fim_min', Fim),
    (   Ini < Fim -> assertz(faixa(Posto, Ini, Fim))
    ;   erro('faixa de ~w: o início deve ser anterior ao fim', [Posto]) ).

carrega_equipamento(E) :-
    (   get_dict(id, E, Id) -> true ; erro('equipamento sem id', []) ),
    (   ( aparelho(Id,_,_,_,_,_) ; fixo(Id,_) ) -> erro('id duplicado: ~w', [Id]) ; true ),
    (   get_dict(potencia_w, E, P), number(P), P > 0, P =:= round(P) -> true
    ;   erro('~w: potencia_w deve ser um inteiro positivo (W)', [Id]) ),
    opt(E, nome, Id, Nome),
    opt(E, categoria, flexivel, Cat),
    (   memberchk(Cat, [flexivel, fixo]) -> true
    ;   erro('~w: categoria deve ser flexivel ou fixo (recebido ~w)', [Id, Cat]) ),
    (   Cat == fixo
    ->  assertz(fixo(Id, P))
    ;   slot_de(E.get(duracao_min, 0), 'duracao_min', D),
        (   D > 0 -> true ; erro('~w: duracao_min deve ser positiva', [Id]) ),
        slot_de(E.get(janela_ini_min, 0),    'janela_ini_min', Lo),
        slot_de(E.get(janela_fim_min, 1440), 'janela_fim_min', Hi),
        (   Lo < Hi -> true ; erro('~w: a janela deve começar antes de terminar', [Id]) ),
        assertz(aparelho(Id, Nome, P, D, Lo, Hi)),
        (   opt(E, habitual_inicio_min, null, H), H \== null
        ->  slot_de(H, 'habitual_inicio_min', SH),
            (   SH + D =< 48 -> assertz(habitual(Id, SH))
            ;   erro('~w: o horário habitual passa de 24:00', [Id]) )
        ;   true )
    ).

carrega_par(Pred, [A, B]) :- !,
    forall(member(X, [A, B]),
           (   aparelho(X,_,_,_,_,_) -> true
           ;   erro('~w: ~w não é um equipamento programável', [Pred, X]) )),
    (   A \== B -> true ; erro('~w: ~w com ele mesmo', [Pred, A]) ),
    msort([A, B], [A1, B1]),                       % incompatibilidade é simétrica
    ( Pred == incompativel -> Fato =.. [Pred, A1, B1] ; Fato =.. [Pred, A, B] ),
    assertz(Fato).
carrega_par(Pred, X) :- erro('~w inválido: ~w', [Pred, X]).

% =====================================================================
% TERMOS -> JSON
% =====================================================================
% Um termo como potencia_excedida(36, 9000, 8000) vira {tipo, args}; a interface escolhe a frase.
termo_json(T, _{tipo: Tipo, args: Args}) :- T =.. [Tipo|Args].

% Uma linha da memória de cálculo: potência x intervalos x preço do posto.
linha_json(P, linha(Posto, N, Preco), _{posto: Posto, intervalos: N, kwh: KWh,
                                        preco_kwh: PrecoR, custo_rs: CustoR}) :-
    KWh is P * N / 2000.0,
    PrecoR is Preco / 100000.0,
    Interno is P * N * Preco,
    rs(Interno, CustoR).

% Item da programação, com a memória de cálculo e (se houver) o comparativo com o habitual.
item_json(PH, inicio(Id, S), J) :-
    aparelho(Id, Nome, P, D, _, _),
    custo(P, D, S, C), rs(C, CR),
    Fim is S + D,
    KWh is P * D / 2000.0,
    por_posto(D, S, Linhas),
    maplist(linha_json(P), Linhas, LJ),
    J0 = _{id: Id, nome: Nome, inicio_slot: S, fim_slot: Fim, potencia_w: P,
           energia_kwh: KWh, custo_rs: CR, por_posto: LJ},
    (   PH == nenhuma
    ->  J = J0.put(habitual, null)
    ;   memberchk(inicio(Id, SH), PH),
        custo(P, D, SH, CH), rs(CH, CHR),
        FimH is SH + D, Eco is CHR - CR,
        J = J0.put(habitual, _{inicio_slot: SH, fim_slot: FimH, custo_rs: CHR, economia_rs: Eco})
    ).

potencia_json(Prog, _{curva_w: Curva, pico_w: Pico, limite_w: L}) :-
    curva(Prog, Curva),
    max_list(Curva, Pico),
    (   limite(L) -> true ; L = null ).

% Comparativo com o horário habitual: só vale se o habitual for uma programação VÁLIDA.
habitual_json(nenhuma, _, null, null) :- !.
habitual_json(PH, Custo, _{valida: Valida, violacoes: VJ, custo_programavel_rs: CHR, curva_w: Curva}, Eco) :-
    findall(V, viola(PH, V), Vs0), sort(Vs0, Vs),
    maplist(termo_json, Vs, VJ),
    custo_programacao(PH, CH), rs(CH, CHR),
    curva(PH, Curva),
    (   Vs == [] -> Valida = true ; Valida = false ),
    economia(Valida, CH, Custo, Eco).

economia(true, CH, Custo, _{rs: R, percentual: Pct}) :- !,
    Dif is CH - Custo,
    rs(Dif, R),
    (   CH > 0 -> Pct is Dif * 100.0 / CH ; Pct = 0.0 ).
economia(false, _, _, null).

resposta_ok(Prog, Custo, Stats, Resp) :-
    (   programacao_habitual(PH) -> true ; PH = nenhuma ),
    maplist(item_json(PH), Prog, Itens),
    custo_fixo(CF), Tot is Custo + CF,
    rs(Custo, CR), rs(CF, CFR), rs(Tot, TotR),
    potencia_json(Prog, Pot),
    habitual_json(PH, Custo, Hab, Eco),
    Resp = _{status: ok, programacao: Itens,
             custo_programavel_rs: CR, custo_fixo_rs: CFR, custo_total_rs: TotR,
             potencia: Pot, habitual: Hab, economia: Eco, estatisticas: Stats}.
