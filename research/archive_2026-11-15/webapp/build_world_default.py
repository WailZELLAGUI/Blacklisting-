"""Builds site/data/world_default.json (world 2027, shown while Python loads in the browser) and
webapp/expected_2027.json (what the browser must reproduce), with the same Python files the site runs (site/py)."""
import json, sys, time
SITE = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/fraudster_plus1/site'
PARAMS = {"seed": 2027, "blacklist": "alert", "eval_days": 90}   # same as the site's default controls
sys.path.insert(0, f'{SITE}/py')
import webapi as W

t0 = time.time()
world = json.loads(W.new_world(json.dumps(PARAMS)))
world["params"] = {k: v for k, v in PARAMS.items() if k != "seed"}
t_world = time.time() - t0
grades, graphs = {}, {}
for preset in ("10k", "rev3", "rev5"):
    for vis in ("V1", "V3"):
        key = f"{preset}|{vis}"
        grades[key] = json.loads(W.grade(json.dumps({"preset": preset, "vis": vis})))
        graphs[key] = {str(f["id"]): json.loads(W.fraud_graph(f["id"])) for f in world["frauds"]}
W.grade(json.dumps({"preset": "rev5", "vis": "V3"}))
rows = json.loads(W.sample_rows(10))
json.dump(dict(world=world, grades=grades, graphs=graphs, rows=rows), open(f'{SITE}/data/world_default.json', 'w'))
exp = dict(seed=2027, frauds=len(world["frauds"]), accounts=world["n_accounts"], rows=world["n_rows"],
           results={p: dict(precision=grades[f"{p}|V3"]["selected"]["precision"], recall=grades[f"{p}|V3"]["selected"]["recall"],
                             tp=grades[f"{p}|V3"]["selected"]["found"], fp=grades[f"{p}|V3"]["selected"]["false_alerts"])
                    for p in ("10k", "rev3", "rev5")}, params=PARAMS)
json.dump(exp, open('/home/claude/fraudster_plus1/webapp/expected_2027.json', 'w'), indent=1)
print(json.dumps(exp), round(t_world, 1), 's')
print('collector share drawn:', world["settings"]["p_collector"], ' collectors:', sum(f["collector"] for f in world["frauds"]),
      ' not traced:', sum(f["collector"] and not f["collector_traced"] for f in world["frauds"]))
