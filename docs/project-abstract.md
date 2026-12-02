# NEXUS: The What-If Engine. Project abstract and presentation outline

## Abstract
Infrastructure fails in chains: a power outage stops a water pump, which closes a building. NEXUS is a full-stack what-if
simulation platform that lets a learner build a directed dependency graph of a campus, apply a hypothetical disruption, and
see which parts are affected directly, which indirectly, and why. A deterministic engine solves the graph step by step
(required, partial and backup dependencies, resource quantities, cycles, recovery), produces an importance-weighted impact
index with a transparent formula, and records a dependency trace for every affected node. Users can test interventions as
versioned scenario variants, compare runs with explicit reliability warnings, explore sensitivity to uncertain capacities,
demands and strengths (sweeps and seeded Monte Carlo with user-chosen distributions), and export reports. An optional AI
assistant words explanations, but every sentence is grounded in numbered facts taken from stored results and any answer that
introduces a number not found in a cited fact is discarded. NEXUS is explicit about its limits: synthetic data, an educational
model, an index that is not a probability, and no claim of real-world prediction.

## Presentation outline (12 to 15 minutes)
1. **The problem** (1 min): cascading failures; why "what if" questions need a model, not a guess.
2. **The idea** (1 min): change one thing, discover everything that follows; a simulator, not a chatbot.
3. **Live demo A** (3 min): load NEXUS Campus; fail the primary grid; 14 of 21 nodes, 0.455; click a node and read its trace.
4. **How it calculates** (2 min): required / partial / backup edges; availability and service level; the impact score formula; deterministic and tested by hand-checkable graphs.
5. **Live demo B** (3 min): intervention (generator to 1000 kW) and comparison 0.455 vs 0.065; the adjusted score and why it exists.
6. **Uncertainty** (2 min): sensitivity sweep and the threshold near 987.5 kW; Monte Carlo with a seed; "assumptions, not probabilities".
7. **Trust and honesty** (2 min): facts-first explanations, AI fact check, reports with provenance; limitations stated on screen.
8. **Engineering** (1 min): FastAPI, SQLAlchemy and Alembic, React; 300+ backend tests, frontend tests, accessibility audit with zero violations, security limits.
9. **Limits and next steps** (1 min): background jobs, authentication, real data validation, PostgreSQL, maps.

## Key results to quote (all reproducible with `docs/demo-guide.md`)
* Primary grid failure: 14 of 21 nodes affected, impact score 0.455, 470 kW electricity unserved.
* Generator raised to 1000 kW: score 0.065. The threshold where the shortfall disappears is 790 ÷ 0.8 = 987.5 kW.
* Same seed, same Monte Carlo results; different seed, different samples.
