# Undervisited Radar

Forecaster for the Make.fun bounty "Undervisited Radar: Rank the Next Roblox
Breakout". Reads one snapshot JSON from `/input/<id>.in`, writes a ranked list
of at most 10 eligible game ids (`visits < 25000`) to `/output/<id>.out`.

## How it works

- **Sustained growth, not level:** log-linear slope of daily visits over the
  game's active days only (pre-release zeros excluded), shrunk by history
  length; young games (< 4 active days) get no slope credit.
- **Smoothness:** penalises the log-fit residual — steady exponential growers
  break out; one-day spikes and noisy games almost never do (0/132 growers
  with residual ≥ 0.3 broke out in the 12 practice snapshots).
- **Quality:** favorites share and session length as staying-power proxies.
- **Penalties:** old games (age > 40), old spikes, and a large gap between the
  daily visits needed to reach 100k in 30 days and the current level.
- **Week type:** platform drift of big games (last 3 days / first 3 days)
  gates the empty list (drift < 0.93 → no breakout week) and sets pick count
  (3 quiet / 6 normal / 10 viral), because extra picks dilute the score on
  quiet weeks.

## Validation (official checker, 12 practice snapshots + ex1)

Mean score 0.678, passes 11/12 at bar 0.4 (p01 0.235, p02 0.454, p03 0.765,
p04 0.450, p05 0.494, p06 0.429, p07 0.719, p08 0.785, p09 0.805,
p10–p12 1.000 via the empty-list gate). Split-half cross-validation:
train on 6 snapshots, test on the other 6 → mean 0.66 both ways.

## Run

```sh
python3 main.py            # reads /input/*.in, writes /output/*.out
```

Python 3.13, stdlib only, deterministic, no network.
