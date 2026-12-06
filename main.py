import json, math, os, statistics, sys

# Undervisited Radar forecaster: ranks eligible games (<25000 visits) most likely
# to reach 100000 visits within 30 days. Pure stdlib, deterministic, no network.
# Score: sustained log-growth (slope over active days, shrunk by history length),
# early slope, robust level, favorites/session quality, penalised by log-fit
# residual (noisy/spike games), old age, old spikes and need-vs-level gap.
# Week type from platform drift of big games gates the empty list and pick count.

def linfit(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0, 0.0, 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    s = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den if den else 0.0
    b = my - s * mx
    r = (sum((y - (b + s * x)) ** 2 for x, y in zip(xs, ys)) / n) ** 0.5
    return s, b, r

def game_score(g):
    d = g.get("daily_visits") or []
    v = g.get("visits") or 0
    act = [x for x in d if x > 0]
    na = len(act)
    if na == 0:
        return -99.0
    ys = [math.log(x) for x in act]
    xs = list(range(na))
    slope, inter, resid = linfit(xs, ys)
    resid_raw = resid
    if na >= 5 and resid > 0.25:
        res = [abs(y - (inter + slope * x)) for x, y in zip(xs, ys)]
        j = res.index(max(res))
        s2, _, r2 = linfit([x for i, x in enumerate(xs) if i != j],
                           [y for i, y in enumerate(ys) if i != j])
        if r2 < resid * 0.8:
            slope, resid = s2, r2
    if na >= 6:
        h = na // 2
        se, _, _ = linfit(list(range(h)), ys[:h])
    else:
        se = slope
    if na < 4:
        slope = 0.0
        se = 0.0
    shrink = na / (na + 4.0)
    med = statistics.median(act)
    fav = (g.get("favorites") or 0) / max(1, v)
    sess = g.get("avg_session_min") or 0
    age = g.get("days_since_release") or 1
    need = (100000 - v) / 30.0
    logneed = math.log(max(1.0, need / max(1.0, med)))
    mx = max(d)
    spike_age = len(d) - 1 - d.index(mx) if d else 99
    s = 12.0 * slope * shrink + 4.2 * se * shrink
    s += 0.36 * (math.log(max(1.0, med)) - 5.5)
    # Cap extreme quality signals: fav share above 0.10 and sessions above
    # 25 min are usually small-sample noise / outliers, not extra signal.
    s += 0.79 * (min(fav, 0.10) - 0.05) * 10 + 0.21 * (min(sess, 25.0) - 13) / 10
    s -= 2.5 * max(0.0, resid_raw - 0.20) + 1.24 * max(0.0, resid - 0.20)
    if age > 40:
        s -= 1.19 * math.log(age / 40.0)
    if age < 4:
        s -= 0.42
    s -= 0.42 * max(0.0, logneed - 1.0)
    if mx > 3 * max(1.0, med) and spike_age > 3:
        s -= 1.68
    if na <= 3:
        # Young games: scale the bonus by observed days (na/3), so a game
        # seen alive for 3 days keeps the full bonus while a 1-day
        # lottery ticket only gets a third of it.
        s += (na / 3.0) * 0.23 * (math.log(max(1.0, med)) - 5.5)
        s += (na / 3.0) * 0.24 * ((fav - 0.05) * 10 + (sess - 13) / 10)
    return s

def rank_snapshot(snap):
    games = snap.get("games") or []
    big = [g for g in games if (g.get("visits") or 0) >= 25000]
    drift = 1.0
    if big:
        def tot(idxs):
            return sum(sum((g.get("daily_visits") or [])[i] for i in idxs
                           if i < len(g.get("daily_visits") or [])) for g in big)
        first = tot([0, 1, 2])
        last = tot([-3, -2, -1])
        if first > 0:
            drift = last / first
    if drift < 0.93:
        return []
    n = 10 if drift > 1.20 else (6 if drift > 1.02 else 3)
    elig = [g for g in games if (g.get("visits") or 0) < 25000]
    ranked = sorted(elig, key=lambda g: (-game_score(g), str(g.get("id"))))
    return [str(g["id"]) for g in ranked[:n]]

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    files = []
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        files = [(sys.argv[1], None)]
        if len(sys.argv) > 2:
            out_dir = os.path.dirname(sys.argv[2]) or "."
    elif os.path.isdir(in_dir):
        files = [(os.path.join(in_dir, f), None)
                 for f in sorted(os.listdir(in_dir)) if f.endswith(".in")]
    if not files and os.path.isdir("input"):
        files = [(os.path.join("input", f), None)
                 for f in sorted(os.listdir("input")) if f.endswith(".in")]
    os.makedirs(out_dir, exist_ok=True)
    for path, _ in files:
        try:
            with open(path, encoding="utf-8") as fh:
                snap = json.load(fh)
            picks = rank_snapshot(snap)
        except Exception:
            picks = []
        base = os.path.basename(path)
        stem = base[:-3] if base.endswith(".in") else base
        if len(sys.argv) > 2 and len(files) == 1 and os.path.isfile(sys.argv[1]):
            out_path = sys.argv[2]
        else:
            out_path = os.path.join(out_dir, stem + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": picks}) + "\n")

if __name__ == "__main__":
    main()
