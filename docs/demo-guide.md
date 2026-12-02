# Demonstration guide

About 15 minutes. Every number below was produced by the real engine on the synthetic NEXUS Campus (21 nodes, 50 connections)
and is checked by the automated tests, so you can use it to confirm your installation. Start with the backend and frontend
running (see the README).

## 1. Load the model
1. **Environments** → **Load NEXUS Campus demo**. Open it: you see the dependency graph (grid, substation, generator, water,
   network, roads, buildings). Drag a node, zoom, search; changes save automatically.
2. **Scenarios** → select the campus → **Add sample scenarios** (four final scenarios appear, labelled as simulated demonstrations).

## 2. Run a disruption and read the result
1. Open **Primary electricity supply failure** → **Run simulation**.
2. Expect: **14 of 21 nodes affected** (1 direct, 13 indirect), **1 failed, 13 degraded**, impact score **0.455**, unserved electricity **470 kW**.
3. Click **Main Substation** in the table: service level **100% → 41%** (320 kW of the 790 kW wanted, because only the 400 kW generator at strength 0.8 remains). The path chips show *Primary Grid Supply → Main Substation*.
4. Note the *assumptions* and *limitations* tab: the score is an index, not a probability.

Other samples: **Water supply −50%**: 11 affected, 0 failed, score 0.133, unserved water 80. **Central Avenue closed**: 9 affected, score 0.207. **Combined disruption**: 17 affected (3 direct), score 0.594.

## 3. Test an intervention and compare
1. **Interventions** → pick the primary-failure lineage → **New intervention version** (it opens the scenario editor). In the interventions panel add *Set capacity* for **Backup Diesel Generator** with **New capacity** 1000 → **Finalize** → **Run simulation**.
2. Expect score **0.065** (1 node affected, unserved electricity 0). The generator needs about 987.5 kW (790 ÷ 0.8) to cover the whole demand.
3. Select both runs → **Compare**: **0.455 vs 0.065**, with the *why* explanation pointing at the Main Substation, where the two runs first diverge. Reliability notes appear when assumptions differ; no universal winner is declared.
4. Optional: add a *Solar Array* node (electricity, 500 kW, importance 0.6) with a backup connection to the Main Substation at strength 0.8. Raw score 0.123, adjusted (shared nodes) 0.127, unserved electricity 70 kW. The adjusted score exists because the added node dilutes the raw denominator.

## 4. How sensitive is it?
1. **Sensitivity** → scenario *Primary electricity supply failure v1* → *Node capacity* → **Backup Diesel Generator**, values `0, 200, 400, 600, 800, 1000, 1200` → **Run sweep**.
2. Unserved electricity: **790, 630, 470, 310, 150, 0, 0**. The impact score falls, then flattens from about 987.5 kW; the *largest step* is between **600 and 800**.
3. **Monte Carlo** tab: triangular 200 / 400 / 1000 for the generator, seed 42, 200 runs. Run it twice: identical results. Change the seed: different samples. The page says the ranges are your assumptions, not probabilities.

## 5. Report and explain
1. **Reports** → the primary-failure simulation → the preview shows events, metrics, traces, any comparison and sensitivity analysis. **Download PDF / JSON / CSV**.
2. On the result page, **Explain this result**: pick *Main Substation* → **Why was a node affected?** Every sentence carries a fact reference such as `[F82]`; open *Facts used*.
3. **Scenarios to test next** gives labelled ideas, not predictions. With no AI key everything above works; with `ANTHROPIC_API_KEY` set, a free-text box appears and answers are fact-checked.

## 6. Failure handling (show that bad input is refused)
* In a sweep, enter one value only: the form explains and disables Run.
* Open `http://127.0.0.1:8000/docs` and try an invalid body: a clear `422` is returned and nothing is stored.
