# CronLens — Matriz de Testes (TESTES.md)

Ambiente: Python 3.12.3, Linux, `python3 -m unittest discover -s tests`.
Resultado final: **54 testes — 54 PASSOU, 0 FALHOU, 0 PENDENTE, 0 BLOQUEADO.**
(43 originais + 11 de regressão dos defeitos H1/H2 da auditoria independente.)

## Parser (TestParse — 12)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| P-01 | `* * * * *` | 60 min, 7 dow, campos livres | igual | PASSOU |
| P-02 | lista+range+step `0,15,30-45/5` | {0,15,30,35,40,45} | igual | PASSOU |
| P-03 | step a partir de valor `5/20` | {5,25,45} | igual | PASSOU |
| P-04 | nomes case-insensitive `jan`/`Mon` | mês 1, dow 1 | igual | PASSOU |
| P-05 | domingo 0, 7 e SUN | todos → {0} | igual | PASSOU |
| P-06 | aliases @daily/@hourly/@weekly | expandem corretos | igual | PASSOU |
| P-07 | `@reboot` | flag reboot=True | igual | PASSOU |
| P-08 | `?` em dom | dom livre, dow restrito | igual | PASSOU |
| P-09 | 4 ou 6 campos | CronError | igual | PASSOU |
| P-10 | valores fora de faixa, step 0, range reverso | CronError em todos | igual | PASSOU |
| P-11 | tokens inválidos (vazio, `abc`, `1,,2`, alias desconhecido, nome inválido) | CronError em todos | igual | PASSOU |
| P-12 | entrada não-string (None) | CronError | igual | PASSOU |

## Agendamento (TestSchedule — 12)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| S-01 | matches seg–sex 09:30 | seg sim, sáb não, 09:31 não | igual | PASSOU |
| S-02 | semântica OU dom/dow (`0 0 13 * FRI`) | 13ª ou sexta casam; sábado 14 não | igual | PASSOU |
| S-03 | next_after estrito | 09:00 exato → dia seguinte | igual | PASSOU |
| S-04 | next_after inclusivo (com e sem segundos) | no minuto exato casa; com 30s pula | igual | PASSOU |
| S-05 | próximo 29/02 a partir de 2025 | 2028-02-29 | igual | PASSOU |
| S-06 | virada de mês | 31/01 23:59 → 01/02 03:15 | igual | PASSOU |
| S-07 | `0 0 31 2 *` nunca roda | CronError (sem loop infinito) | igual | PASSOU |
| S-08 | next_runs `*/30` ×3 ordenado | 00:30, 01:00, 01:30 | igual | PASSOU |
| S-09 | next_runs count=0 | CronError | igual | PASSOU |
| S-10 | runs_between 3 execuções; fim ≤ início | 3 itens; CronError no invertido | igual | PASSOU |
| S-11 | tzinfo preservado (UTC) | tzinfo UTC na saída | igual | PASSOU |
| S-12 | `@reboot` agendar | CronError claro | igual | PASSOU |

## Explicação (TestExplain — 6)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| E-01 | `0 9 * * *` EN | contém "9:00" | igual | PASSOU |
| E-02 | `30 9 * * MON-FRI` PT | contém segunda/sexta-feira | igual | PASSOU |
| E-03 | `* * * * *` | "every minute" | igual | PASSOU |
| E-04 | dom+dow restritos | nota de semântica OR | igual | PASSOU |
| E-05 | `@reboot` | explicação de startup | igual | PASSOU |
| E-06 | lang inválida | ValueError | igual | PASSOU |

## Lint (TestLint — 7)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| L-01 | expressão limpa `0 9 * * MON-FRI` | sem avisos | igual | PASSOU |
| L-02 | `* * * * *` | EVERY_MINUTE | igual | PASSOU |
| L-03 | `0 0 31 2 *` e `0 0 30 2 *` | NEVER_RUNS | igual | PASSOU |
| L-04 | `0 0 31 2,3 *` | IMPOSSIBLE_DAY | igual | PASSOU |
| L-05 | `0 0 13 * FRI` | DOM_DOW_OR | igual | PASSOU |
| L-06 | `*/5 * * * *` | HIGH_FREQUENCY | igual | PASSOU |
| L-07 | `0 10 * * SAT,SUN` | WEEKEND_ONLY | igual | PASSOU |

## CLI (TestCli — 6)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| C-01 | explain texto | exit 0, contém 9:00 | igual | PASSOU |
| C-02 | explain PT + JSON | JSON válido, lang=pt | igual | PASSOU |
| C-03 | next JSON com --from/--count | ["2026-01-05 09:00:00", "2026-01-06 09:00:00"] | igual | PASSOU |
| C-04 | validate ok / inválido | exit 0 / exit 1 com `error:` no stderr | igual | PASSOU |
| C-05 | lint `* * * * *` | exit 0, imprime EVERY_MINUTE | igual | PASSOU |
| C-06 | --from inválido | exit 1, erro limpo sem traceback | igual | PASSOU |

## Regressão H1 — limites do agendamento (TestRegressionH1ScheduleBounds — 7)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| R1-01 | `0 0 29 2 *` a partir de 9996-02-29 (próximo 29/02 seria no ano 10000) | CronError | CronError | PASSOU |
| R1-02 | `* * * * *` a partir de 9999-12-31 23:59:30 | CronError (sem OverflowError cru) | CronError | PASSOU |
| R1-03 | `0 0 1 1 *` a partir de 9999-06-01 | CronError (sem ValueError cru) | CronError | PASSOU |
| R1-04 | salto de hora em 9999-12-31 23:30 (`0 23 * * *`) | CronError | CronError | PASSOU |
| R1-05 | next_runs a partir de 9996-02-29 | CronError | CronError | PASSOU |
| R1-06 | busca válida a partir de 29/02 (2024-02-29) | 2028-02-29 00:00 | igual | PASSOU |
| R1-07 | execução existente perto do teto (9999-12-25) | encontrada normalmente | igual | PASSOU |

## Regressão H2 — estricção do parser (TestRegressionH2ParserStrictness — 4)

| ID | Descrição | Esperado | Obtido | Status |
|---|---|---|---|---|
| R2-01 | dígitos Unicode: `٣`, `５`, `१२`, range `١-٥`, step `*/５` | FieldError em todos | igual | PASSOU |
| R2-02 | inteiro gigante de 5000 dígitos (valor e step) | FieldError (sem ValueError cru do `int()`) | igual | PASSOU |
| R2-03 | inteiro de 201 dígitos | FieldError (fora de faixa) | igual | PASSOU |
| R2-04 | dígitos ASCII seguem válidos (`5`, `*/5`) | parse normal | igual | PASSOU |

## Validações fora da suíte (evidência manual registrada)

| ID | Procedimento | Resultado | Status |
|---|---|---|---|
| M-01 | `pip install -e .` em venv limpa + `examples/library_usage.py` + console script `cronlens next "@weekly"` | instalou; exemplo rodou; próximos domingos 2026-01-11 e 2026-01-18 | PASSOU |
| M-02 | `cronlens check examples/crontab.txt` | 5/6 válidas, 1 inválida detectada, exit 1 | PASSOU |
| M-03 | Saída real capturada em `docs/demo-output.txt` e renderizada em `assets/banner.svg` | confere com a execução | PASSOU |

## Defeitos encontrados e corrigidos durante o desenvolvimento

1. **Busca de próxima execução podia passar do ano 9999** (versão inicial):
   o limite era contado em iterações, mas os saltos de mês/dia consumiam
   anos por iteração; `0 0 31 2 *` quebrava com `ValueError: year 10000`.
   Corrigido com deadline de parede de 10 anos; coberto por S-07.
2. **Comentário do exemplo `crontab.txt`** chamava `0 0 31 2 *` de
   "INVALID", mas a sintaxe é válida — quem sinaliza é o lint (NEVER_RUNS).
   Comentário corrigido para não contradizer o comportamento real.
3. **H1 (High, auditoria independente)** — `next_after` vazava
   `ValueError`/`OverflowError` crus ao buscar perto do teto representável
   (ano 9999): salto de mês de dezembro/9999 (`year 10000`), saltos de
   minuto/hora/dia além de `datetime.max`, inclusive em buscas a partir de
   29/fev. Corrigido: deadline de 10 anos com clamp (`_search_deadline`:
   29/fev → 28/fev no ano-alvo; perto de 9999 → `datetime.max`) e toda a
   aritmética da busca dentro de guarda que converte
   `OverflowError`/`ValueError` em `CronError`. Coberto por R1-01…R1-07.
4. **H2 (High, auditoria independente)** — o parser aceitava dígitos
   Unicode (`٣`, `５`, `१२`, ranges e steps), porque `str.isdigit()` e
   `int()` os aceitam, e vazava `ValueError` cru para literais gigantes
   (limite de dígitos do `int()`). Corrigido: conversão centralizada em
   `_to_int`, que só aceita dígitos ASCII (com sinal `-` opcional em
   valores) e converte qualquer `ValueError` do `int()` em `FieldError`.
   Coberto por R2-01…R2-04.

## Auditoria independente

**1ª auditoria (pré-correção): FALHOU** — 2 achados High bloqueadores
(H1 e H2, acima). Publicação suspensa até correção e nova auditoria.

**2ª auditoria (pós-correção, 2026-12-18): PASSOU.**
Procedimento (como auditor externo, sobre o código corrigido):
- Reprodução dos probes originais de H1/H2: todos agora resultam em
  `CronError`/`FieldError` ou no resultado válido esperado.
- Fuzz dinâmico: ~500 probes hostis — tokens Unicode (arábico-indic,
  fullwidth, devanagari, sobrescrito `²`, frações, numerais romanos),
  literais de 100 a 10.000 dígitos, sinais duplicados, separadores
  quebrados — em todas as posições (valor, range, step, todos os campos);
  e expressões válidas × datetimes extremos (`datetime.min`,
  `datetime.max`, 29/fev, 31/12/9999, com e sem tzinfo) em
  `next_after`/`next_runs`/`runs_between`/`matches`/`explain`/`lint`/CLI.
  Resultado: **nenhum vazamento** — só `CronError` ou sucesso; a CLI sai
  com código 1 e `error:` limpo, sem traceback.
- Varredura estática: o único `int()` restante no pacote está dentro de
  `_to_int` (guardado); toda a aritmética de datas de `schedule.py` está
  dentro da guarda de `next_after` ou de `_search_deadline`; nenhum
  `TODO`/`FIXME`/placeholder no código, testes, exemplos ou docs.
- Consistência README × código: todas as saídas de exemplo do README
  foram reexecutadas e conferem exatamente (explain EN/PT, next de
  29/02, lint NEVER_RUNS, check 5/6 com exit 1, `library_usage.py`);
  contagem de testes atualizada de 43 para 54 no README EN/PT e no
  CHANGELOG.
- Observação (não bloqueadora, comportamento intencional e testado):
  `explain(lang=...)` inválido levanta `ValueError` simples — é um
  parâmetro enumerado da API, não entrada cron; o teste E-06 documenta
  esse contrato.
