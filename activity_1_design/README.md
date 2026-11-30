# Atividade 1 — Especificação e desenho

Esta atividade documenta a arquitetura do Controller e dos Agents, os três fluxos do protocolo original, as suas garantias e as propostas de melhoria. A fonte académica é o documento de apoio de Carlos Serrão (novembro de 2024, figuras 1–4).

- [Especificação do protocolo original](protocol_specification.md)
- [Notação criptográfica](protocol_specification.md#notação-criptográfica)
- [Análise de segurança](protocol_specification.md#análise-de-segurança) e [melhorias propostas](protocol_specification.md#melhorias-propostas)

## Diagramas

- **Figura 1 — Arquitetura.** [Mermaid](diagrams/system_architecture.mmd) · [SVG](diagrams/system_architecture.svg) · [PDF](diagrams/system_architecture.pdf)
- **Figura 2 — Inicialização do Controller.** [Mermaid](diagrams/controller_setup.mmd) · [SVG](diagrams/controller_setup.svg) · [PDF](diagrams/controller_setup.pdf)
- **Figura 3 — Inicialização dos Agents.** [Mermaid](diagrams/agent_setup.mmd) · [SVG](diagrams/agent_setup.svg) · [PDF](diagrams/agent_setup.pdf)
- **Figura 4 — Comunicação entre Agents.** [Mermaid](diagrams/agent_communication.mmd) · [SVG](diagrams/agent_communication.svg) · [PDF](diagrams/agent_communication.pdf)

Os ficheiros Mermaid são as fontes editáveis. Os PDF vetoriais podem ser incluídos em LaTeX com `\includegraphics` do pacote `graphicx`. Ajustar a largura e a altura máximas do diagrama de comunicação mantendo a proporção, dada a sua extensão vertical.

Consultar a [rastreabilidade dos requisitos](../docs/REQUIREMENTS_TRACEABILITY.md) para relacionar o desenho com as restantes atividades.
