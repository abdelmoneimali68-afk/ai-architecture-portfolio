# ai-architecture-portfolio

Coursework and capstone for the AI Architecture Design course (MLOps MENA Academy).
Capstone domain: **Internal Operations Assistant** (RAG + read-only tools).

| Folder | Contents |
| ------ | -------- |
| [capstone/](capstone/) | Architecture document and walkthrough slides (PDF) |
| [diagrams/](diagrams/) | C1, C2 Deployment, C3 Dual-Path (.drawio + PNG) |
| [poc/](poc/) | Runnable PoC + 8 eval cases ([how to run](poc/README.md)) |
| [docs/](docs/) | One document per session |
| [adr/](adr/) | Architecture decision records |

**Demo video (4 min):** [link here]

## How this project was built
I used AI tools as a pair-designer and pair-programmer:
- **Claude**: discussed each design step with me, reviewed my sections,
  and drafted the final architecture document and slide deck.
- **Claude Code**: wrote the PoC code and eval runner from my design.

My role: I chose the domain, ranked the NFRs, made the ADR and Day-1
decisions, drew the C1/C2/C3 diagrams, reviewed all generated work,
and ran and checked the evals. I found the retrieval typo limitation
while testing; the rate-limit issue came up in review and I had it fixed.
