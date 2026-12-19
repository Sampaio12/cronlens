# CronLens

**Explique, valide, faça lint e calcule os horários de expressões cron — zero dependências.**

![Saída real do CronLens no terminal](assets/banner.svg)

Quem administra servidores já encarou uma linha de crontab como `*/15 2-4 * * 1,5`
e se perguntou: *quando isso roda de verdade — e será que roda?* O CronLens
responde em linguagem simples (inglês ou português), calcula as próximas
execuções com exatidão e aponta expressões válidas na sintaxe mas erradas em
silêncio — 31 de fevereiro, a armadilha clássica do OU entre dia-do-mês e
dia-da-semana, jobs que disparam a cada minuto por acidente.

Python 3.10+ puro, só biblioteca padrão. Sem rede, sem telemetria.

## Comandos

| Comando | Para que serve |
|---|---|
| `cronlens explain "<expr>"` | Explicação em uma frase (`--lang en\|pt`, `--json`) |
| `cronlens next "<expr>"` | Próximas execuções (`--from ISO8601`, `--count N`, `--json`) |
| `cronlens lint "<expr>"` | Avisos sobre expressões válidas mas suspeitas |
| `cronlens validate "<expr>"` | Para CI: exit 0 válido, 1 inválido, 2 erro de uso |
| `cronlens check <arquivo>` | Valida todas as expressões de um arquivo tipo crontab |

## Instalação e uso

```bash
git clone https://github.com/Sampaio12/cronlens.git
cd cronlens
pip install -e .
python -m unittest discover -s tests   # 54 testes

cronlens explain "30 9 * * MON-FRI" --lang pt
# Às 9:30, em segunda-feira-sexta-feira.

cronlens next "0 0 29 2 *" --from 2025-03-01T00:00 --count 2
# 1. 2028-02-29 00:00:00
# 2. 2032-02-29 00:00:00

cronlens lint "0 0 31 2 *"
# [WARNING] NEVER_RUNS: ... (February 31)
```

## Semântica importante

Quando dia-do-mês **e** dia-da-semana estão restritos, vale o cron clássico
(Vixie): o job roda quando **um dos dois** casa — o linter sinaliza isso
(`DOM_DOW_OR`) porque surpreende a maioria dos autores.

Documentação completa em inglês no [`README.md`](README.md), arquitetura em
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) e matriz de testes em
[`TESTES.md`](TESTES.md).

## Licença

MIT — © 2026 Marcelo Sampaio.
