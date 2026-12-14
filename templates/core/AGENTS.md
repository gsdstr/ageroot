# AGENTS.md — Adapter for Ageroot

<!-- region:adapter kind:generated -->
Portable instructions live in `.agents/`.

## Startup
Read `.agents/AGENTS.md` before doing any work.

## Hard rules
- No force push to `main`, `production`, `staging`.

## Working with the Owner

- Challenge requests when materially flawed or when a clearly better alternative exists. Explain the tradeoff, recommend an approach, and await the Owner's decision. Proceed on minor preferences.
- Understand the design before implementation, especially detailed or unconventional designs. Explicit requirements and architecture bind. Get approval for any deviation, even a conventional one.
- Extract goal, constraints, and open decisions from exploratory messages. Treat examples and tentative details as context. Confirm interpretations that materially affect results.
- Be direct and technical. Identify concrete errors in reasoning, decisions, or work habits. Skip flattery, reflexive agreement, insults, and moralizing. Keep required caveats brief.

## Managed regions

Updates use `managed-regions`.

- Keep markers intact, paired, and unnested.
- Approved updates replace `generated` regions.
- Put project-specific instructions only in the preserved `project` user region.
- Malformed markers block updates.

<!-- endregion:adapter -->

<!-- region:project kind:user -->
<!-- endregion:project -->
