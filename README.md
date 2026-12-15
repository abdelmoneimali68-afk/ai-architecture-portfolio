# ai-architecture-portfolio

Coursework and capstone for the AI Architecture Design course (MLOps MENA Academy).
Capstone domain: **Internal Operations Assistant** (RAG + read-only tools).

| Folder | Contents |
| ------ | -------- |
| [capstone/](capstone/) | Architecture document and walkthrough slides (PDF) |
| [diagrams/](diagrams/) | C1, C2 Deployment, C3 Dual-Path (.drawio + PNG) |
| [poc/](poc/) | Runnable PoC + 8 eval cases ([how to run](poc/README.md)) |
| Session notes | [Session 4: RAG Design Notes](Session_4_Internal_Operations_Assistant_RAG_Design_Notes.pdf), [Session 5: Deployment Architecture Notes](Session_5_Internal%20Operations%20Assistant%20Deployment%20Architecture%20Notes.pdf) (PDF) |
| [Wiki](https://github.com/abdelmoneimali68-afk/ai-architecture-portfolio/wiki) | Course exercise: [Marketing Automation with AI Agents (Architecture Decisions)](https://github.com/abdelmoneimali68-afk/ai-architecture-portfolio/wiki/Marketing-Automation-with-AI-Agents-(Architecture-Decisions)) (principles, ADRs, ARB checklist). Capstone ADRs are in the architecture document, section A.4 |

**Demo video (4 min):** [https://youtu.be/0sWgU80gVdo]

## How this project was built
I used AI tools as a pair-designer and pair-programmer:
- **Claude**: discussed each design step with me, reviewed my sections,
  and drafted the final architecture document and slide deck.
- **Claude Code**: wrote the PoC code and eval runner from my design.

My role: I chose the domain, ranked the NFRs, made the ADR and Day-1
decisions, drew the C1/C2/C3 diagrams, reviewed all generated work,
and ran and checked the evals. I found the retrieval typo limitation
while testing; the rate-limit issue came up in review and I had it fixed.
