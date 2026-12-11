:- encoding(utf8).
/*  demo.pl -- O mesmo cenário de cenarios/demo.json, escrito direto como fatos Prolog.

        ?- [energia, demo].
        ?- plano(Prog, Custo), rs(Custo, Reais).
        ?- programacao_habitual(H), custo_programacao(H, C), rs(C, R).
        ?- programacao_habitual(H), viola(H, Motivo).      % (falha = habitual é válida)
*/

% Tarifa Branca, Equatorial PA (ANEEL, REH 3.608/2026, TE+TUSD), em 1e-5 R$/kWh.
tarifa(fora_ponta,    84514).
tarifa(intermediario, 141108).
tarifa(ponta,         218303).
faixa(intermediario, 28, 31).     % 14:00-15:30
faixa(ponta,         31, 36).     % 15:30-18:00

limite(8000).

fixo(geladeira, 61).

% aparelho(Id, Nome, PotW, DurSlots, JanelaIni, JanelaFim)
aparelho(maquina_lavar,   'Máquina de lavar',  207,  3, 16, 44).   % 90 min, 08:00-22:00
aparelho(secadora,        'Secadora',         1500,  2, 16, 44).   % 60 min
aparelho(ar_condicionado, 'Ar-condicionado',  1065,  8, 30, 46).   % 4 h,   15:00-23:00
aparelho(chuveiro,        'Chuveiro',         5500,  1, 32, 42).   % 30 min, 16:00-21:00

precede(maquina_lavar, secadora).                % lavar antes de secar
incompativel(ar_condicionado, chuveiro).         % mesmo circuito elétrico

% horário em que a pessoa liga hoje
habitual(maquina_lavar,   32).    % 16:00
habitual(secadora,        35).    % 17:30
habitual(ar_condicionado, 35).    % 17:30 (depois do banho)
habitual(chuveiro,        34).    % 17:00
