# Energia: planejamento na Tarifa Branca com Prolog + CLP(FD)

Dado um dia, os aparelhos da casa (potência, duração, janela permitida), um limite de potência e as
tarifas da Tarifa Branca, o **Prolog** decide a que horas ligar cada aparelho para pagar o menos possível,
respeitando o limite, as incompatibilidades e as precedências (lavar antes de secar).
O Python só edita o cenário (em JSON), chama o Prolog e desenha a resposta.

## Como rodar
Requisitos: SWI-Prolog >= 9 (`swipl` no PATH, ou variável `SWIPL`) e Python >= 3.10.
```
pip install -r requirements.txt
streamlit run interface/app.py            # interface (com editor de aparelhos, limite e tarifas)
```

## Estrutura
```
prolog/energia.pl   o modelo inteiro, em 6 seções (fatos, custo, restrições, otimização, validação, diagnóstico)
prolog/demo.pl      o cenário de demonstração escrito como fatos Prolog
prolog/main.pl      ponte JSON <-> fatos (stdin/stdout)
cenarios/*.json     demo, limite_apertado, impossivel (exemplos, somente leitura)
dados/              cópia de trabalho com o que foi editado na tela (criada sozinha; apagar = voltar ao original)
interface/          app.py (entrada: menu, cabeçalho, navegação), planejamento.py (otimizar + resultado),
                    equipamentos.py (lista, diálogos adicionar/editar/remover, regras), configuracoes.py (limite,
                    preços e horários dos postos), cenario.py (dados do cenário), estilo.py (CSS e componentes),
                    graficos.py (Altair), explicacao.py ("Por que esse plano"), motor.py (chama o swipl), ui.py
```

## O que dá para fazer na tela
- **Planejamento**: resumo dos equipamentos e das tarifas, botão **Otimizar horários**, indicadores, tabela da
  programação, linha do tempo de 24 h, potência simultânea e o JSON trocado com o Prolog.
- **Equipamentos**: botão **Adicionar**, editar e remover por linha (em diálogos). Cada um tem potência, duração,
  janela permitida e horário habitual (opcional). "Carga fixa" é para o que fica ligado o dia todo (geladeira).
  Regras entre aparelhos: "só começa depois que terminar", "termina antes de começar" e "nunca ao mesmo tempo que".
- **Configurações** (também em diálogo, pelo botão Editar do Planejamento): limite de potência (ou sem limite),
  os três preços R$/kWh e os horários da ponta e do intermediário.
O editor só mexe em dados; o Prolog valida de novo e decide. Edições vão para dados/ e o menu lateral tem
"Restaurar cenário original".

## Decisões de projeto
- **Um dia, 48 slots de 30 min.** Horários e durações que não são múltiplos de 30 min são rejeitados, nunca arredondados.
- **Tudo inteiro** (o CLP(FD) só trabalha com inteiros): watts, slots e preço em 1e-5 R$/kWh (a precisão da ANEEL).
  Uma única conversão para reais: `R$ = custo / 2e8`. Preços com mais de 5 casas são rejeitados, não arredondados.
- **Prolog decide tudo**: custo por posto, curva de potência, violações do horário habitual e diagnóstico.
  O Python só formata (frases, HH:MM) e desenha.
- **Violações e causas saem como termos** (`potencia_excedida(36, 6626, 5700)` vira `{tipo, args}`); a tela escolhe a frase.

## Limitações
- Um dia só (sem virada de dia, fim de semana, feriado ou bandeira); uma execução por aparelho.
- Sem preferências "soft" (ex.: preferir o horário habitual).
- Horários de ponta/intermediário do cenário de demonstração são **aproximados**; confirme na fatura.
- Estimativa só de energia (TE+TUSD), sem tributos. Preços: ANEEL, REH 3.608/2026, Equatorial PA, B1 Branca.
