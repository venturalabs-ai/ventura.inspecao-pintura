# ventura.inspecao-pintura

Agente QA/QC especializado em **inspeção de pintura industrial e revestimentos anticorrosivos**, com decisões determinísticas para condições ambientais e espessura, rastreabilidade de evidências e aprovação humana obrigatória para aceite final.

## Capacidades

- Avaliação da janela ambiental: Ta, Ts, UR, ponto de orvalho e delta T.
- Registro e análise de WFT/DFT sem alterar medições originais.
- Sugestão de defeitos e rascunho de RNC com plano de reinspeção.
- Estados formais de inspeção e bloqueio de aprovação autônoma.
- Tools Pydantic com campos extras proibidos.
- Loop assíncrono com timeout, orçamento e resultado terminal preservado.
- MCP por adapter injetável, allowlist de tools e referências de segredo.
- OpenTelemetry opcional com no-op seguro por padrão.

## Limites

Este projeto não substitui a especificação do contrato, ficha técnica do fabricante, ITP/PIP, normas aplicáveis nem a decisão do inspetor responsável. A IA não aprova inspeções, fecha RNCs ou declara conformidade normativa sem revisão humana identificada.

## Instalação

```bash
python -m pip install -e ".[dev]"
```

## Uso por CLI

Crie um arquivo `inspection.json`:

```json
{
  "asset": "Pipe Rack PR-01",
  "coating_system": "Primer epóxi + intermediária high build + PU",
  "specification_reference": "PIP-001 Rev. 2",
  "environmental_conditions": [
    {
      "air_temperature_c": 29.0,
      "surface_temperature_c": 31.0,
      "relative_humidity_percent": 72.0,
      "dew_point_c": 25.0,
      "instrument_id": "TH-001"
    }
  ],
  "thickness_measurements": [
    {
      "kind": "DFT",
      "value_micrometers": 252,
      "location": "Solda S-01",
      "coat": "Sistema completo",
      "instrument_id": "DFT-001"
    }
  ]
}
```

Execute:

```bash
ventura-inspecao-pintura inspection.json --nominal-dft 250 --maximum-rh 85
```

O resultado será `reject`, `hold` ou `human_review`; a CLI nunca retorna aprovação humana automática.

## Uso como biblioteca

```python
from ventura_inspecao_pintura import Inspection, InspectionAgent

inspection = Inspection.model_validate(payload)
assessment = InspectionAgent().assess(inspection, nominal_dft_micrometers=250)
print(assessment.final_decision)
```

## Desenvolvimento

```bash
ruff check .
```

```bash
mypy src
```

```bash
pytest -q
```

```bash
python scripts/run_evals.py
```

```bash
python -m build
```

## Estrutura

- `src/ventura_inspecao_pintura/domain`: modelos e políticas determinísticas.
- `application`: agente, guardrails, loop e catálogo de tools.
- `infrastructure`: adapters MCP e observabilidade.
- `presentation`: persona de redação, sem autoridade operacional.
- `prompts`: contrato do agente especialista.
- `evals`: casos comportamentais e semânticos.

## Segurança

Consulte `SECURITY.md`. Não inclua fotos, prompts integrais, laudos, dados pessoais ou credenciais em métricas e logs.

## Licença

MIT. Consulte `LICENSE` e `NOTICE`.
