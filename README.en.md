# xg-vs-xgot

[Türkçe](README.md) | **English**

*Is finishing a skill or luck? Calibrated xG and xGOT models built on StatsBomb open data.*

Finishing in football is usually measured as goals minus expected goals (xG). That gap mixes shot quality, goalkeeping and luck. This project tests whether a model that also knows where the shot was heading in the goal measures finishing more reliably.

<img src="rapor/img/statsbomb-logo.png" alt="StatsBomb" width="260">

Data source: [StatsBomb Open Data](https://github.com/statsbomb/open-data)

## Short answer

**The main hypothesis was not supported.** SGA, which measures shot placement, could not be shown to be a more reliable measure of finishing than Goals − npxG. The difference in reliability is 0.05, with a 95% interval of −0.04 to 0.15.

- With either metric, one season of shots is not enough to separate good finishers from lucky ones.
- With many shots, a difference can be seen: over 2,583 shots, Messi's SGA is 2.9 goals per 100. This observation was not planned in advance, so it is a hint, not evidence.
- Both models, npxG and npxGOT, met every success criterion set in advance, on held-out test matches.

| Term | Meaning |
| --- | --- |
| npxG | Probability that a non-penalty shot is scored, given what is known when it is taken |
| npxGOT | Probability of a goal once the shot's placement in the goal is also known; 0 for shots off target |
| SGA | npxGOT − npxG; the value the shooter adds through placement |

## Data

The project processes 3,961 matches and 101,227 shots. Of the 99,746 non-penalty shots, 34,255 were on target and 10,233 were goals. Computed goals equal the official score in every match. Player analyses are limited to the four leagues with full or near-full coverage in 2015/16: Premier League, La Liga, Serie A and Ligue 1.

## Model results

Measured on 780 matches that were not used for model selection.

| npxG, 19,347 shots | Log loss | Brier | AUC | Predicted / actual goals |
| --- | ---: | ---: | ---: | ---: |
| Logistic baseline | 0.2757 | 0.0788 | 0.788 | 0.990 |
| Model-Core (no player positions) | 0.2737 | 0.0785 | 0.792 | 0.991 |
| **Model-360 (with player positions)** | **0.2637** | **0.0755** | **0.810** | **0.997** |
| `statsbomb_xg` (reference) | 0.2704 | 0.0763 | 0.800 | 0.934 |

| npxGOT, 6,742 shots on target | Log loss | Brier | AUC | Predicted / actual goals |
| --- | ---: | ---: | ---: | ---: |
| npxG only | 0.4989 | 0.1644 | 0.774 | 1.010 |
| **npxGOT** | **0.3420** | **0.1079** | **0.908** | **0.999** |

Log loss and Brier measure prediction error, so lower is better. AUC measures how well goals are separated from other shots; closer to 1 is better.

Read the comparison with the reference model with caution: this project's model was trained on matches from the same dataset, which gives it an advantage.

![Predicted and observed goal rates](rapor/img/kalibrasyon-en.svg)

![Mean npxGOT by area of the goal](rapor/img/kale-agzi-en.svg)

## Answers to the research questions

### Q1. Is SGA more reliable? Not shown.

Each player's matches were split at random into two halves 200 times, and the halves were compared. A value of 0 means there is no relationship between them.

| Sample | Players | SGA | Goals − npxG | Difference |
| --- | ---: | ---: | ---: | ---: |
| **Four leagues, ≥ 50 shots (primary)** | 189 | 0.03 | −0.02 | 0.05 [−0.04, 0.15] |
| Four leagues, ≥ 30 shots | 428 | 0.01 | −0.02 | 0.04 [−0.02, 0.12] |
| Four leagues, ≥ 80 shots | 54 | 0.06 | 0.07 | −0.01 [−0.17, 0.11] |
| All data, ≥ 50 shots | 431 | 0.05 | 0.06 | −0.01 [−0.07, 0.07] |

![Split-half reliability](rapor/img/guvenilirlik-en.svg)

SGA would need an estimated 1,900 shots or so to reach a reliability of 0.50. The lower end of the 95% interval is 265 shots; the upper end could not be determined. For comparison, only 23 players in the four leagues took 100 shots or more.

![Player SGA by number of shots](rapor/img/huni-en.svg)

The band shows the approximate 95% range that chance alone would produce if players did not differ in skill; 92.6% of the 431 players fall inside it. Messi's SGA is 2.9 per 100 shots [1.9, 3.8].

### Q2. Do extra goals come from the shooter or the goalkeeper? Could not be separated.

The 103 players who scored more than expected did so by 206 goals in total. Of these, 99 come from SGA and 107 from Goals − npxGOT. The second part combines goalkeeping, luck and model error. In a hierarchical model that estimates shooter and goalkeeper effects together, neither was distinguishable from zero.

### Q3. Who are the most efficient finishers? No firm ranking is possible.

A player picked at random already has a 5% chance of being in the top 10.

| Player | Shots | Goals | Total SGA | Goals − npxG | Top-10 probability |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gareth Bale | 81 | 19 | 5.3 | 8.3 | 15% |
| Karim Benzema | 98 | 24 | 4.6 | 4.5 | 13% |
| Zlatan Ibrahimović | 142 | 31 | 4.5 | 8.3 | 13% |
| Gonzalo Higuaín | 179 | 33 | 4.1 | 7.5 | 12% |
| Lionel Messi | 151 | 23 | 3.9 | 2.3 | 11% |

### Q4. What do goalkeeper and defender positions add? A clear improvement.

They lower npxG log loss by 0.010 [0.008, 0.012], about five times the gain from moving from the logistic baseline to Model-Core.

### Q5. Which goalkeepers prevented the most goals? Handanovič leads, but the list is not firm.

A goalkeeper picked at random has an 11% chance of being in the top 10. Split-half reliability is −0.09 [−0.25, 0.07].

| Goalkeeper | Shots on target faced | Goals conceded | Goals prevented | Top-10 probability |
| --- | ---: | ---: | ---: | ---: |
| Samir Handanovič | 140 | 28 | 11.9 | 55% |
| Keylor Navas | 118 | 27 | 6.7 | 32% |
| Heurelho Gomes | 165 | 43 | 6.0 | 27% |
| Vincent Enyeama | 116 | 22 | 5.6 | 28% |
| Jaume Doménech | 81 | 18 | 5.0 | 26% |

## What we expected and what we found

Before modelling began, we wrote a [pre-project report](<rapor/xG vs xGOT Proje Ön Raporu v2.pdf>) setting out our expectations. The [final report](<rapor/xG vs xGOT Proje Sonuç Raporu.pdf>) compares them with the results. Both are in Turkish. We found the recording-precision leak during the project and added it to the pre-project report afterwards.

**As expected**

| Topic | Expectation | Result |
| --- | --- | --- |
| Model quality | The models would meet numeric thresholds set in advance | All met |
| Data leakage | High likelihood, high impact | Confirmed and prevented; a second leak was found during the project |
| Small samples | High risk; avoid firm rankings | Confirmed; rankings are given as probabilities |

**Different from expected**

| Topic | Expectation | Result |
| --- | --- | --- |
| Main hypothesis | SGA would be more reliable | Not supported |
| Skill gap between players | Assumed to be 0.01–0.03 goals per shot | 0.004 for SGA; upper bound 0.012 |
| Shots needed for reliability | About 30–270 for SGA | About 1,900; lower bound 265 |
| Value of player positions | Might be small | Clear |
| Calibration method | Platt or isotonic might be needed | Not needed; raw predictions were already calibrated |
| Women's and men's data | Unclear whether to train together | Training together was better for both |

**Changes to the plan:** The Wyscout and Understat comparisons were not carried out. Secondary questions such as assist type, defensive pressure and weak-foot finishing were not examined, nor was the check that leaves out shots the goalkeeper pushed onto the post (`Saved to Post`). The web interface has not been completed yet.

## Guarding against data leakage

- **End location:** For a saved shot, StatsBomb records where the ball was stopped, not where it would have crossed the goal line. That x value almost gives away the goal on its own, so it is never passed to the model; the horizontal position is projected onto the goal line instead.
- **Recording precision:** Projected saves take in-between decimal values, while goals stay on a 0.1-unit grid. In the trial model used to test for this leak, rounding the position to 0.25 m steps lowered AUC from 0.918 to 0.879; the difference was leakage. These values do not belong to the final model above.
- **Checks:** Model inputs come from a single place, and columns that are not allowed raise an error. Both leaks are covered by permanent tests.

## Limitations

- **Projection bias:** npxGOT has an AUC of 0.85 against saves recorded on the goal line and 0.90–0.94 against the others. Part of that gap may come from the projection method. The answer to Q1 did not change when only saves near the line were used.
- **Height:** The height at which saved shots would have crossed the line is unknown. When height was left out entirely, five of the top 20 finishers changed.
- **Single season:** The main results cover 2015/16 only. A small skill gap may have gone undetected.
- **Barcelona archive:** Outside 2015/16, the La Liga seasons in the data contain only Barcelona matches. Leaving them out of training raised Messi's SGA per 100 shots from 2.9 to 3.3; SGA for players in the four leagues barely changed (correlation 0.995).
- **Generalisation:** With the Premier League left out of training, the model overestimated its goals by 8%.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 or later. Code comments and generated reports are in Turkish.

```
uv sync
uv run python -m xgot.download          # pinned commit, about 1.1 GB; resumes if interrupted
uv run python -m xgot.shots             # shot and freeze-frame tables
uv run python -m xgot.coverage          # data audit
uv run python -m xgot.npxg select       # selection on development matches only
uv run python -m xgot.npxg evaluate     # held-out test matches
uv run python -m xgot.npxgot select
uv run python -m xgot.npxgot evaluate
uv run python -m xgot.players           # player and goalkeeper analyses
uv run python -m xgot.bias              # Barcelona archive check
uv run python -m xgot.figures           # figures, in Turkish and English
uv run pytest
```

## License

The code is released under the [MIT License](LICENSE). That license does not cover the data, which is subject to the [StatsBomb user agreement](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf): raw data may not be redistributed, and neither the data nor analyses derived from it may be used commercially. For this reason the `data/` folder is not included in the repository.
