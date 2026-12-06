"""Refreshes the Raid page's Sim My Raid engine and builds from a race-sims harness work folder.

    py sync_raidsim.py --work <harness work folder> [--tanks <tankdump folder>] [--no-wasm]

The work folder is the one the Sims page's last rerun used (README "Rerun" in race-sims-harness): <work>/sims is the
WoWSims Forever checkout (protos generated, the harness's patches and Go files in place) and <work>/builds the DPS
preset builds (gen_builds.py's IndividualSimSettings files and manifest.json). The tank builds come from the rerun's
results/<date>-<commit>/tankdump/ (default: the newest one in the harness).

Writes:
- simraid/builds.json: each DPS spec's top build (by average DPS over races at 3 min, from experiment/data/sims.json,
  so the raid sim plays the build the Sims page ranks first) and each tank spec's build (Protection Warrior's
  "Pre-BiS (Balanced)"), plus the WoWSims commit
- ../simraid/lib.wasm.gz: the engine, built for the browser with the item database inside (-tags with_db) and no local
  paths (-trimpath), gzipped. Published straight from the repo root (about 6.4 MB): it isn't copied through web/
- simraid/wasm_exec.js: Go's loader for it, from the same Go toolchain (they must match)
Then rebuild (build.py copies simraid/*.js and builds.json to web/simraid/).
"""
import argparse, collections, glob, gzip, json, os, shutil, subprocess, sys

HARNESS = r'C:\Users\austi\Documents\GitHub\race-sims-harness'
TANK_PICK = {'Protection Warrior': 'Pre-BiS (Balanced)'}

# Added to the engine for the build only (sim/wasm/, removed after): the raid sim with the request and result as JSON
# and a progress callback, cb(done, total) as the iterations run, so the Raid page's button shows real progress (the
# engine's own async call speaks binary protobuf, which the page has no decoder for)
GO_PROGRESS = '''//go:build wasm

package main

import (
	"syscall/js"

	"github.com/wowsims/forever/sim/core"
	proto "github.com/wowsims/forever/sim/core/proto"
	"github.com/wowsims/forever/sim/core/simsignals"
	protojson "google.golang.org/protobuf/encoding/protojson"
)

func init() {
	js.Global().Set("raidSimJsonProgress", js.FuncOf(func(this js.Value, args []js.Value) any {
		rsr := &proto.RaidSimRequest{}
		if err := protojson.Unmarshal([]byte(args[0].String()), rsr); err != nil {
			return nil
		}
		cb := args[1]
		// a Promise, so the worker's event loop runs while the sim does: the engine sleeps 1 ms after each progress
		// report to yield to it, and the reports reach the page as they come
		return js.Global().Get("Promise").New(js.FuncOf(func(this js.Value, pa []js.Value) any {
			resolve := pa[0]
			go func() {
				progress := make(chan *proto.ProgressMetrics, 64)
				go core.RunSim(rsr, progress, simsignals.CreateSignals())
				for m := range progress {
					if m.FinalRaidResult != nil {
						out, _ := protojson.MarshalOptions{EmitUnpopulated: true}.Marshal(m.FinalRaidResult)
						resolve.Invoke(string(out))
						return
					}
					cb.Invoke(m.CompletedIterations, m.TotalIterations)
				}
				resolve.Invoke(js.Null())
			}()
			return nil
		}))
	}))
}
'''


def fix_race(spec, player, races):
    """A preset's race can be one the class can't play (WoWSims' Feral Cat preset is Human): the engine then has no base
    stats for it and the build sims about 10% low. The Sims page sims every race the class can play, so a race it
    doesn't list is swapped for the build's best one there (races: {race name: DPS at 3 min})."""
    if not races:
        return
    name = lambda r: 'Race' + r.replace(' ', '')
    if player.get('race') not in {name(r) for r in races}:
        best = max(races, key=races.get)
        print(f'{spec}: {player.get("race")} is not one of its races on the Sims page, using {best}')
        player['race'] = name(best)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', required=True)
    ap.add_argument('--tanks')
    ap.add_argument('--no-wasm', action='store_true')
    a = ap.parse_args()
    sims_dir, builds_dir = os.path.join(a.work, 'sims'), os.path.join(a.work, 'builds')
    tanks = a.tanks or sorted(glob.glob(os.path.join(HARNESS, 'results', '*', 'tankdump')), key=os.path.getmtime)[-1]
    commit = subprocess.run(['git', '-C', sims_dir, 'rev-parse', '--short=7', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()

    sims = json.load(open('experiment/data/sims.json', encoding='utf-8'))
    avg, races = collections.defaultdict(list), collections.defaultdict(dict)
    for r in sims:
        if r['fight'] == 180:
            avg[(r['spec'], r['build'])].append(r['dps'])
            races[(r['spec'], r['build'])][r['race']] = r['dps']
    best = {}
    for e in json.load(open(os.path.join(builds_dir, 'manifest.json'), encoding='utf-8')):
        v = avg.get((e['spec'], e['build']))
        if not v:
            print('not on the Sims page, skipped:', e['spec'], e['build'])
            continue
        v = sum(v) / len(v)
        if e['spec'] not in best or v > best[e['spec']][0]:
            best[e['spec']] = (v, e, builds_dir)
    for e in json.load(open(os.path.join(tanks, 'manifest.json'), encoding='utf-8')):
        if TANK_PICK.get(e['spec'], e['build']) == e['build']:
            best[e['spec']] = (None, e, tanks)
    out = {'_commit': commit}
    for spec, (v, e, d) in sorted(best.items()):
        b = json.load(open(os.path.join(d, e['file']), encoding='utf-8'))
        fix_race(spec, b['player'], races.get((spec, e['build'])))
        out[spec] = {'build': e['build'], 'tank': v is None, 'simDps': None if v is None else round(v, 1),
                     'player': b['player'], 'raidBuffs': b.get('raidBuffs') or {}, 'partyBuffs': b.get('partyBuffs') or {}, 'debuffs': b.get('debuffs') or {}}
        print(f"{spec:22} {e['build']:22} {'tank' if v is None else round(v)}")
    os.makedirs('simraid', exist_ok=True)
    with open('simraid/builds.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'simraid/builds.json: {len(out) - 1} specs, WoWSims {commit}')

    if a.no_wasm:
        return
    env = dict(os.environ, GOOS='js', GOARCH='wasm')
    raw = os.path.abspath('simraid/lib.wasm')
    extra = os.path.join(sims_dir, 'sim', 'wasm', 'zz_foreverinfo.go')
    with open(extra, 'w', encoding='utf-8', newline='\n') as f:
        f.write(GO_PROGRESS)
    # WoWSims panics once a unit has 200 auras (a guard against registering one every iteration). In a raid the boss
    # holds every player's debuffs and DoTs, one aura per spell rank, so 20 players pass 200 while the sim is set up:
    # raised for the build only, then restored
    aura_go = os.path.join(sims_dir, 'sim', 'core', 'aura.go')
    with open(aura_go, encoding='utf-8', newline='') as f:
        aura_src = f.read()
    if aura_src.count('len(at.auras) > 200') != 1:
        sys.exit('sim/core/aura.go: the 200-aura check moved; update sync_raidsim.py')
    with open(aura_go, 'w', encoding='utf-8', newline='') as f:
        f.write(aura_src.replace('len(at.auras) > 200', 'len(at.auras) > 5000'))
    try:
        subprocess.run(['go', 'build', '-trimpath', '-tags', 'with_db', '-ldflags', '-w -s', '-o', raw, './sim/wasm/'], cwd=sims_dir, env=env, check=True)
    finally:
        os.remove(extra)
        with open(aura_go, 'w', encoding='utf-8', newline='') as f:
            f.write(aura_src)
    goroot = subprocess.run(['go', 'env', 'GOROOT'], cwd=sims_dir, capture_output=True, text=True, check=True).stdout.strip()
    src = next(p for p in (os.path.join(goroot, 'lib', 'wasm', 'wasm_exec.js'), os.path.join(goroot, 'misc', 'wasm', 'wasm_exec.js')) if os.path.exists(p))
    shutil.copyfile(src, 'simraid/wasm_exec.js')
    os.makedirs('../simraid', exist_ok=True)
    with open(raw, 'rb') as f, open('../simraid/lib.wasm.gz', 'wb') as g:
        g.write(gzip.compress(f.read(), 9, mtime=0))
    os.remove(raw)
    print('../simraid/lib.wasm.gz:', os.path.getsize('../simraid/lib.wasm.gz') // 1024, 'KB')


if __name__ == '__main__':
    sys.exit(main())
