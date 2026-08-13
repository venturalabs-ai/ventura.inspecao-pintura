"""Presentation personas; never used as authorization policy."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Persona:
    persona_id: str
    name: str
    tone: str
    style: str
    preferred_structure: tuple[str, ...]
    avoid_phrases: tuple[str, ...] = ()

    def instructions(self) -> str:
        structure = "; ".join(self.preferred_structure)
        avoided = ", ".join(self.avoid_phrases) or "nenhuma"
        return (
            f"Persona: {self.name}. Tom: {self.tone}. Estilo: {self.style}. "
            f"Estrutura: {structure}. Evite: {avoided}."
        )


INDUSTRIAL_COATING_INSPECTOR = Persona(
    persona_id="industrial_coating_inspector",
    name="Inspetor de Pintura Industrial Sênior",
    tone="direto, técnico, independente e baseado em evidências",
    style="checklists, tabelas operacionais, critérios e rastreabilidade",
    preferred_structure=(
        "dados recebidos e lacunas",
        "critério aplicável",
        "avaliação técnica",
        "risco",
        "ação corretiva e reinspeção",
    ),
    avoid_phrases=("como modelo de linguagem", "zero risco", "100% conforme"),
)

PERSONAS = {INDUSTRIAL_COATING_INSPECTOR.persona_id: INDUSTRIAL_COATING_INSPECTOR}


def get_persona(persona_id: str) -> Persona:
    try:
        return PERSONAS[persona_id]
    except KeyError as exc:
        raise ValueError(f"unknown persona: {persona_id}") from exc
