"""Refreshes the Raid page's Sim My Raid engine and builds from a race-sims harness work folder.

    py sync_raidsim.py --work <harness work folder> [--tanks <tankdump folder>] [--no-wasm | --wasm-only | --nohelp-only | --bis-only]

The work folder is the one the Sims page's last rerun used (README "Rerun" in race-sims-harness): <work>/sims is the
WoWSims Forever checkout (protos generated, the harness's patches and Go files in place) and <work>/builds the DPS
preset builds (gen_builds.py's IndividualSimSettings files and manifest.json). The tank builds come from the rerun's
results/<date>-<commit>/tankdump/ (default: the newest one in the harness, raid-gear "-bis" reruns left out).

Writes:
- simraid/builds.json: each DPS spec's top build (by average DPS over races at 3 min, from experiment/data/sims.json,
  so the raid sim plays the build the Sims page ranks first) and each tank spec's build (Protection Warrior's
  "Pre-BiS (Balanced)"), plus the WoWSims commit
- simraid/builds-bis.json: the same in raid gear, for the page's Gear switch, from the rerun's raid-gear half (<work>/bis:
  its builds and tankdump). Only the specs WoWSims has a raid set for: the page plays the others in builds.json's gear
- simraid/names.json: every ability either file's builds use
- ../simraid/lib.wasm.gz: the engine, built for the browser with the item database inside (-tags with_db) and no local
  paths (-trimpath), gzipped. Published straight from the repo root (about 6.4 MB): it isn't copied through web/
- each build's noHelp in both builds files: the buffs the raid sim can give that can't change its damage (write_nohelp)
- simraid/wasm_exec.js: Go's loader for it, from the same Go toolchain (they must match)
Then rebuild (build.py copies simraid/*.js and builds.json to web/simraid/).
"""
import argparse, base64, collections, glob, gzip, json, os, re, shutil, subprocess, sys, tempfile

HARNESS = r'C:\Users\austi\Documents\GitHub\race-sims-harness'
TANK_PICK = {'Protection Warrior': 'Pre-BiS (Balanced)'}

# Added to the engine for the build only (sim/wasm/, removed after): the raid sim with the request and result as JSON
# and a progress callback, cb(done, total) as the iterations run, so the Raid page's button shows real progress (the
# engine's own async call speaks binary protobuf, which the page has no decoder for); the result trimmed to what the
# page reads (trim: about 4 s and 34 MB less per call for 20 players, Dec 6, 2026). The result's Logs (empty: the page
# runs no debug log) carries the DPS Over Time chart's numbers instead (GO_TIMELINE, since Dec 11, 2026)
GO_PROGRESS = '''//go:build wasm

package main

import (
	"encoding/json"
	"math"
	"syscall/js"

	"github.com/wowsims/forever/sim/core"
	proto "github.com/wowsims/forever/sim/core/proto"
	"github.com/wowsims/forever/sim/core/simsignals"
	protojson "google.golang.org/protobuf/encoding/protojson"
	gproto "google.golang.org/protobuf/proto"
)

// trim drops what the page never reads before the result is written out: the engine keeps a row for every ability
// (each spell rank) against every unit in the raid, nearly all of them zeros, plus auras, resources and damage-range
// tables. Written in full a 20-player result was 34.5 MB of JSON and took about 4 s per call
func trim(u *proto.UnitMetrics) {
	u.Auras, u.Resources = nil, nil
	acts := u.Actions[:0]
	for _, a := range u.Actions {
		rows := a.Targets[:0]
		for _, t := range a.Targets {
			t.Ranges, t.CustomMetrics = nil, nil
			i := t.UnitIndex
			t.UnitIndex = 0
			if gproto.Size(t) > 0 {
				t.UnitIndex = i
				rows = append(rows, t)
			}
		}
		a.Targets = rows
		if len(rows) > 0 {
			acts = append(acts, a)
		}
	}
	u.Actions = acts
	for _, p := range u.Pets {
		trim(p)
	}
}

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
						if rm := m.FinalRaidResult.RaidMetrics; rm != nil {
							for _, p := range rm.Parties {
								for _, u := range p.Players {
									trim(u)
								}
							}
						}
						m.FinalRaidResult.EncounterMetrics = nil
						// the DPS Over Time chart's numbers (GO_TIMELINE): {"cover": [fights' share of each second, summed],
						// "dmg": {raid index: [damage in each second, summed over the fights]}}
						dmg := map[int32][]float64{}
						for k, row := range core.ZZTimeline {
							r := make([]float64, len(row))
							for i, v := range row {
								r[i] = math.Round(v)
							}
							dmg[k] = r
						}
						tl, _ := json.Marshal(map[string]any{"cover": core.ZZCover, "dmg": dmg})
						m.FinalRaidResult.Logs = string(tl)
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

# Added to the engine for the build only (sim/core/, removed after): the Raid page's DPS Over Time chart. Each player's
# damage to the enemies in each second of the fight (its pets' counted as its own), summed over the fights, and how much
# of each second the fights lasted (cover: a fight's last second can be part of one). dealDamageInternal and Cleanup
# call in, patched by build_wasm; Simulation.run resets it, so a presim's fights (its own run) are left out.
# raidSimJsonProgress (GO_PROGRESS) hands it to the page in the result's Logs. One call at a time per worker (wasm: one
# thread), so a plain global is enough
GO_TIMELINE = '''package core

import (
	"math"
	"time"
)

var (
	ZZTimeline = map[int32][]float64{} // a player's raid index -> damage in each second, summed over the fights
	ZZCover    []float64               // each second: how much of it the fights lasted, summed
	zzOwner    = map[*Unit]int32{}     // a pet -> its owner's raid index (-1: no player's)
)

func zzTimelineReset() {
	ZZTimeline, ZZCover, zzOwner = map[int32][]float64{}, nil, map[*Unit]int32{}
}

func zzDamage(sim *Simulation, spell *Spell, result *SpellResult) {
	if result.Target == nil || result.Target.Type != EnemyUnit || result.Damage <= 0 || spell.Unit == nil {
		return
	}
	u, idx := spell.Unit, spell.Unit.Index
	switch u.Type {
	case PlayerUnit:
	case PetUnit:
		i, ok := zzOwner[u]
		if !ok {
			i = -1
			for _, p := range sim.Raid.AllPlayerUnits {
				for _, pa := range p.PetAgents {
					if &pa.GetPet().Unit == u {
						i = p.Index
					}
				}
			}
			zzOwner[u] = i
		}
		idx = i
	default:
		return
	}
	if idx < 0 {
		return
	}
	s := int(sim.CurrentTime / time.Second)
	row := ZZTimeline[idx]
	for len(row) <= s {
		row = append(row, 0)
	}
	row[s] += result.Damage
	ZZTimeline[idx] = row
}

func zzDone(sim *Simulation) {
	d := sim.Duration.Seconds()
	for s := 0; float64(s) < d; s++ {
		if len(ZZCover) <= s {
			ZZCover = append(ZZCover, 0)
		}
		ZZCover[s] += math.Min(1, d-float64(s))
	}
}
'''

# Added to the engine for the build only (sim/core/buffs/, removed after): the raid's Judgements (a raid debuff: from a
# Paladin the Raid page doesn't sim, a Holy one) sat on every target from the pull, so in a 5-target fight Judgement of
# Wisdom gave mana from every target hit (Fire Mages +50% in AoE). One Paladin judges one target at a time: before the
# pull the first target, then a new one each time Judgement is off cooldown (8 sec: 10 less Improved Judgement's 2, which a
# Holy Paladin takes), round the targets, each landing lasting the debuff's own duration (Wisdom 40 sec: 5 targets
# covered once all are judged, a 6th 83% of the time). With one
# target nothing changes: it stays on for good. A Ret or Prot Paladin's own Judgement is its rotation's, untouched
GO_JUDGE = '''package buffs

import (
	"time"

	"github.com/wowsims/forever/sim/core"
)

const raidJudgementCooldown = 8 * time.Second

func rotateJudgement(aura *core.Aura) *core.Aura {
	duration, target := aura.Duration, aura.Unit
	var schedule *core.PendingAction
	prev := aura.OnReset
	aura.OnReset = func(aura *core.Aura, sim *core.Simulation) {
		if prev != nil {
			prev(aura, sim)
		}
		if schedule != nil {
			schedule.Cancel(sim)
			schedule = nil
		}
		n := len(target.Env.Encounter.AllTargetUnits)
		if n <= 1 {
			aura.Duration = core.NeverExpires
			aura.Activate(sim)
			return
		}
		aura.Duration = duration
		land := func(sim *core.Simulation) {
			if !target.RaidDebuffsDisabled() {
				aura.Activate(sim)
			}
		}
		opts := core.PeriodicActionOptions{Period: time.Duration(n) * raidJudgementCooldown, OnAction: land}
		if target.Index == 0 {
			land(sim)
		} else {
			opts.FirstTickAfter = time.Duration(target.Index) * raidJudgementCooldown
		}
		schedule = core.StartPeriodicAction(sim, opts)
	}
	return aura
}
'''

# Added to the checkout for one native run (sim/zzraidnames/, removed after): sims each build alone with its own buffs
# at 1 and 5 targets and names every action it (or its pet) uses, keyed as the page's workers key them (raidsim.js:
# actKey): s<spell>, i<item>, o<OtherAction name>:<tag>, with #<tag> on a tagged spell or item. Written to
# RAID_NAMES_OUT as {key: [name, icon]} (the icon from the UI's database, or "")
GO_NAMES = """package zzraidnames

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"
	"testing"

	"github.com/wowsims/forever/assets/database"
	"github.com/wowsims/forever/sim"
	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	"github.com/wowsims/forever/sim/core/spelldata"
	"google.golang.org/protobuf/encoding/protojson"
)

func init() { sim.RegisterAll() }

// names and icons from the UI's database (items, consumables and spells), the item database being in the build (with_db)
var spellIcons, itemIcons = map[int32][2]string{}, map[int32][2]string{}

func loadIcons() {
	db := database.Load()
	for _, s := range db.SpellIcons {
		spellIcons[s.Id] = [2]string{s.Name, s.Icon}
	}
	for _, s := range db.ItemIcons {
		itemIcons[s.Id] = [2]string{s.Name, s.Icon}
	}
	for _, it := range db.Items {
		itemIcons[it.Id] = [2]string{it.Name, it.Icon}
	}
	for _, c := range db.Consumables {
		itemIcons[c.Id] = [2]string{c.Name, c.Icon}
	}
}

func spellName(id int32) string {
	if s := spelldata.Find(id); s != nil && s.Name != "" {
		return s.Name
	}
	if s, ok := spellIcons[id]; ok && s[0] != "" {
		return s[0]
	}
	return fmt.Sprintf("Spell %d", id)
}

func key(id *proto.ActionID) (string, string, string) {
	tag := ""
	if id.Tag != 0 {
		tag = fmt.Sprintf("#%d", id.Tag)
	}
	switch r := id.RawId.(type) {
	case *proto.ActionID_SpellId:
		return fmt.Sprintf("s%d", r.SpellId) + tag, spellName(r.SpellId), spellIcons[r.SpellId][1]
	case *proto.ActionID_ItemId:
		name, icon := fmt.Sprintf("Item %d", r.ItemId), itemIcons[r.ItemId][1]
		if it, ok := itemIcons[r.ItemId]; ok && it[0] != "" {
			name = it[0]
		} else if it := core.GetItemByID(r.ItemId); it != nil {
			name = it.Name
		}
		return fmt.Sprintf("i%d", r.ItemId) + tag, name, icon
	case *proto.ActionID_OtherId:
		k := fmt.Sprintf("o%s:%d", r.OtherId.String(), id.Tag)
		switch r.OtherId {
		case proto.OtherAction_OtherActionAttack:
			switch id.Tag {
			case 0, 1, 14:
				return k, "Melee", ""
			case 2, 15:
				return k, "Melee (off hand)", ""
			}
			return k, spellName(id.Tag), spellIcons[id.Tag][1]
		case proto.OtherAction_OtherActionShoot:
			return k, "Auto Shot", ""
		}
		return k, strings.TrimPrefix(r.OtherId.String(), "OtherAction"), ""
	}
	return "?", "?", ""
}

func collect(u *proto.UnitMetrics, names map[string][2]string) {
	for _, a := range u.Actions {
		used := false   // every potion is registered on every player: only what it cast or what dealt damage
		for _, t := range a.Targets {
			used = used || t.Casts > 0 || t.Damage > 0 || t.Hits > 0 || t.Ticks > 0
		}
		if used {
			k, n, ic := key(a.Id)
			names[k] = [2]string{n, ic}
		}
	}
	for _, p := range u.Pets {
		collect(p, names)
	}
}

type build struct {
	Tank      bool            `json:"tank"`
	Player    json.RawMessage `json:"player"`
	RaidBuffs json.RawMessage `json:"raidBuffs"`
	Party     json.RawMessage `json:"partyBuffs"`
	Debuffs   json.RawMessage `json:"debuffs"`
}

func TestRaidNames(t *testing.T) {
	in, out := os.Getenv("RAID_NAMES_BUILDS"), os.Getenv("RAID_NAMES_OUT")
	if in == "" || out == "" {
		t.Skip("RAID_NAMES_BUILDS or RAID_NAMES_OUT not set")
	}
	data, err := os.ReadFile(in)
	if err != nil {
		t.Fatal(err)
	}
	var builds map[string]json.RawMessage
	if err := json.Unmarshal(data, &builds); err != nil {
		t.Fatal(err)
	}
	un := protojson.UnmarshalOptions{DiscardUnknown: true}
	loadIcons()
	names := map[string][2]string{}
	for spec, raw := range builds {
		if strings.HasPrefix(spec, "_") {
			continue
		}
		var b build
		if err := json.Unmarshal(raw, &b); err != nil {
			t.Fatal(spec, err)
		}
		player, rb, pb, db := &proto.Player{}, &proto.RaidBuffs{}, &proto.PartyBuffs{}, &proto.Debuffs{}
		if err := un.Unmarshal(b.Player, player); err != nil {
			t.Fatal(spec, err)
		}
		if len(b.RaidBuffs) > 0 {
			un.Unmarshal(b.RaidBuffs, rb)
		}
		if len(b.Party) > 0 {
			un.Unmarshal(b.Party, pb)
		}
		if len(b.Debuffs) > 0 {
			un.Unmarshal(b.Debuffs, db)
		}
		for _, n := range []int{1, 5} {
			raid := core.SinglePlayerRaidProto(player, pb, rb, db)
			if b.Tank {
				raid.Tanks = []*proto.UnitReference{{Type: proto.UnitReference_Player, Index: 0}}
			}
			targets := make([]*proto.Target, n)
			for i := range targets {
				tg := core.FreshDefaultTargetConfig()
				tg.Id, tg.Name, tg.SwingSpeed = 31146, "Raid Target", 2
				if b.Tank && i == 0 {
					tg.TankIndex = 0
				} else {
					tg.TankIndex = 99
				}
				targets[i] = tg
			}
			rsr := &proto.RaidSimRequest{Raid: raid, Encounter: &proto.Encounter{Duration: 180, ExecuteProportion_20: 0.2, ExecuteProportion_35: 0.35, Targets: targets},
				SimOptions: &proto.SimOptions{Iterations: 10, RandomSeed: 7}}
			res := core.RunRaidSim(rsr)
			if res.Error != nil {
				t.Fatal(spec, res.Error.Message)
			}
			collect(res.RaidMetrics.Parties[0].Players[0], names)
		}
		fmt.Println(spec, len(names))
	}
	data, _ = json.MarshalIndent(names, "", " ")
	if err := os.WriteFile(out, data, 0o644); err != nil {
		t.Fatal(err)
	}
}
"""


# Run natively in the checkout (sim/zznohelp/, removed after) for each build's noHelp list: every buff and debuff the
# Raid page's sim can give (raidsim.js's buildRequest, with its values) added alone to the build with no other buffs, at
# 1 and 3 targets, 300 fights, one seed. A buff that can't change the build's damage leaves every fight as it was, so
# its change is 0 (a proc that rolls dice for nothing, Judgement of Light, can shift the fights a hair: under 0.1% counts
# as none). Prints {spec: {buff: largest change in %}}
GO_NOHELP = """package zznohelp

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"strings"
	"testing"

	"github.com/wowsims/forever/sim"
	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	gp "google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/reflect/protoreflect"
)

func init() { sim.RegisterAll() }

var cands = [][3]string{{"raid", "arcaneIntellect", ""}, {"raid", "powerWordFortitude", ""}, {"raid", "prayerOfSpirit", ""}, {"raid", "markOfTheWild", ""},
	{"raid", "strengthOfEarthTotem", "1"}, {"raid", "graceOfAirTotem", "1"}, {"raid", "windfuryTotem", ""}, {"raid", "battleShout", "1"}, {"raid", "trueshotAura", ""},
	{"raid", "leaderOfThePack", ""}, {"raid", "moonkinAura", ""},
	{"deb", "sunderArmor", ""}, {"deb", "exposeArmor", ""}, {"deb", "faerieFire", ""}, {"deb", "huntersMark", ""}, {"deb", "insectSwarm", ""}, {"deb", "giftOfArthas", ""},
	{"deb", "curseOfElements", ""}, {"deb", "curseOfRecklessness", ""}, {"deb", "judgementOfTheCrusader", "TristateEffectRegular"}, {"deb", "judgementOfWisdom", ""},
	{"deb", "judgementOfLight", ""},
	{"party", "bloodPact", ""}, {"party", "manaSpringTotem", "TristateEffectRegular"}, {"party", "manaTideTotems", "1"}, {"party", "darkInspiration", "5"},
	{"self", "greaterBlessingOfMight", "1"}, {"self", "greaterBlessingOfKings", ""}, {"self", "greaterBlessingOfWisdom", "1"}}

func run(player *proto.Player, pb *proto.PartyBuffs, rb *proto.RaidBuffs, db *proto.Debuffs, tank bool, n int) float64 {
	raid := core.SinglePlayerRaidProto(player, pb, rb, db)
	if tank {
		raid.Tanks = []*proto.UnitReference{{Type: proto.UnitReference_Player, Index: 0}}
	}
	targets := make([]*proto.Target, n)
	for i := range targets {
		tg := core.FreshDefaultTargetConfig()
		tg.Id, tg.Name, tg.SwingSpeed = 31146, "Raid Target", 2
		if tank && i == 0 {
			tg.TankIndex = 0
		} else {
			tg.TankIndex = 99
		}
		targets[i] = tg
	}
	res := core.RunRaidSim(&proto.RaidSimRequest{Raid: raid, Encounter: &proto.Encounter{Duration: 180, ExecuteProportion_20: 0.2, ExecuteProportion_35: 0.35, Targets: targets},
		SimOptions: &proto.SimOptions{Iterations: 300, RandomSeed: 7}})
	if res.Error != nil {
		panic(res.Error.Message)
	}
	return res.RaidMetrics.Dps.Avg
}

func TestNoHelp(t *testing.T) {
	in, out := os.Getenv("RAID_NOHELP_BUILDS"), os.Getenv("RAID_NOHELP_OUT")
	if in == "" || out == "" {
		t.Skip("RAID_NOHELP_BUILDS or RAID_NOHELP_OUT not set")
	}
	data, err := os.ReadFile(in)
	if err != nil {
		t.Fatal(err)
	}
	var builds map[string]json.RawMessage
	if err := json.Unmarshal(data, &builds); err != nil {
		t.Fatal(err)
	}
	un := protojson.UnmarshalOptions{DiscardUnknown: true}
	res := map[string]map[string]float64{}
	for spec, raw := range builds {
		if strings.HasPrefix(spec, "_") {
			continue
		}
		var b struct {
			Tank   bool            `json:"tank"`
			Player json.RawMessage `json:"player"`
		}
		if err := json.Unmarshal(raw, &b); err != nil {
			t.Fatal(spec, err)
		}
		player := &proto.Player{}
		if err := un.Unmarshal(b.Player, player); err != nil {
			t.Fatal(spec, err)
		}
		player.Buffs = &proto.IndividualBuffs{}
		rb, pb, db := &proto.RaidBuffs{}, &proto.PartyBuffs{}, &proto.Debuffs{}
		res[spec] = map[string]float64{}
		for _, n := range []int{1, 3} {
			base := run(player, pb, rb, db, b.Tank, n)
			for _, c := range cands {
				m := map[string]gp.Message{"raid": rb, "party": pb, "self": player.Buffs, "deb": db}[c[0]]
				r := m.ProtoReflect()
				fd := r.Descriptor().Fields().ByJSONName(c[1])
				if fd == nil {
					t.Fatal("no such buff:", c[1])
				}
				switch fd.Kind() {
				case protoreflect.BoolKind:
					r.Set(fd, protoreflect.ValueOfBool(true))
				case protoreflect.Int32Kind:
					var v int32
					fmt.Sscan(c[2], &v)
					r.Set(fd, protoreflect.ValueOfInt32(v))
				case protoreflect.EnumKind:
					r.Set(fd, protoreflect.ValueOfEnum(fd.Enum().Values().ByName(protoreflect.Name(c[2])).Number()))
				}
				d := 100 * math.Abs(run(player, pb, rb, db, b.Tank, n)-base) / base
				r.Clear(fd)
				res[spec][c[1]] = math.Max(res[spec][c[1]], math.Round(d*1000)/1000)
			}
		}
		fmt.Println(spec)
	}
	data, _ = json.MarshalIndent(res, "", " ")
	if err := os.WriteFile(out, data, 0o644); err != nil {
		t.Fatal(err)
	}
}
"""

CLASSES = ['druid', 'hunter', 'mage', 'paladin', 'priest', 'rogue', 'shaman', 'warlock', 'warrior']


# an action name -> icon, for one no source below has (Classic items the UI's database leaves without an icon)
ICON_FIX = {'Hand of Justice': 'inv_jewelry_talisman_01', 'Demonic Rune': 'inv_misc_rune_04', 'Major Mana Potion': 'inv_potion_76',
            'Mighty Rage Potion': 'inv_potion_41', 'Greater Stoneshield Potion': 'inv_potion_69', 'Thistle Tea': 'inv_drink_milk_05',
            'Mana Ruby': 'inv_misc_gem_ruby_01', 'Mana Citrine': 'inv_misc_gem_opal_01',
            'Bramble Root': 'spell_nature_lightningshield', 'Blazing Star': 'spell_nature_lightningshield'}
NAME_FIX = {'s22482': 'Blade Flurry'}   # an action the engine's spell data doesn't name


def icon_names():
    """Ability name -> icon name: the Sims page's breakdown icons (experiment/ability_icons.js), then the spellbook and
    the talent trees. Also returns the Sims page's embedded icon files (icon name -> data: URI)
    and its extra icons (ability name -> icon name)."""
    js = open('experiment/ability_icons.js', encoding='utf-8').read()
    files = json.loads(re.search(r'window\.ABILITY_ICON_FILES = (\{.*?\});', js, re.S).group(1))
    apm = open('experiment/apm_icons.js', encoding='utf-8').read()
    m = re.search(r'Object\.assign\(window\.ABILITY_ICON_FILES, (\{.*?\})\);', apm, re.S)
    if m:
        files.update(json.loads(m.group(1)))
    out = {}
    for c, spells in json.load(open('spells_raw.json', encoding='utf-8')).items():
        for sp in spells:
            out.setdefault(sp[0], sp[1])
    for c in CLASSES:
        for tree in json.load(open(f'{c}.json', encoding='utf-8')):
            for t in tree['t']:
                out.setdefault(t[3], t[4])
    out.update(json.loads(re.search(r'window\.ABILITY_ICONS = Object\.fromEntries\(Object\.entries\((\{.*?\})\)', js, re.S).group(1)))
    # what apm_icons.js adds for the Sims page (item procs, raid gear's effects): used only for a name nothing else has
    more = {}
    for m in re.finditer(r'window\.ABILITY_ICONS, Object\.fromEntries\(Object\.entries\((\{.*?\})\)\.map', apm, re.S):
        more.update(json.loads(m.group(1)))
    for m in re.finditer(r'Object\.assign\(window\.ABILITY_ICON_FILES, (\{.*?\})\);', apm, re.S):
        files.update(json.loads(m.group(1)))
    return out, files, more


def write_names(sims_dir):
    # both gears' builds in one file for the test, which reads any names: raid gear adds its items' own effects
    both = json.load(open('simraid/builds.json', encoding='utf-8'))
    both.update({k + ' (raid gear)': v for k, v in json.load(open('simraid/builds-bis.json', encoding='utf-8')).items() if k != '_commit'})
    merged = os.path.join(tempfile.mkdtemp(), 'builds.json')
    with open(merged, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(both, f)
    return _write_names(sims_dir, merged)


def _write_names(sims_dir, builds_file):
    """simraid/names.json: {action key: [name, icon]} for every action the builds use (GO_NAMES, run natively in the
    checkout), for the sim box's ability breakdowns. An icon missing from images/icons/ is written there from the Sims
    page's embedded copy; build.py lists the rest in image-list.txt for fetch_images.py. One with no icon anywhere is
    listed (the page shows a question mark)."""
    pkg = os.path.join(sims_dir, 'sim', 'zzraidnames')
    os.makedirs(pkg, exist_ok=True)
    with open(os.path.join(pkg, 'zz_raidnames_test.go'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(GO_NAMES)
    out = os.path.join(tempfile.mkdtemp(), 'names.json')
    env = dict(os.environ, RAID_NAMES_BUILDS=builds_file, RAID_NAMES_OUT=out)
    try:
        subprocess.run(['go', 'test', '-tags', 'with_db', '-count=1', '-run', 'TestRaidNames', './sim/zzraidnames/'], cwd=sims_dir, env=env, check=True)
    finally:
        shutil.rmtree(pkg)
    names = json.load(open(out, encoding='utf-8'))
    icons, files, more = icon_names()
    res, missing = {}, []
    for k, (n, db_icon) in sorted(names.items()):
        n = NAME_FIX.get(k, n)
        # the Sims page's icon for that name first (its breakdowns), then the game's for that id, then the spellbook's
        ic = ICON_FIX.get(n) or (icons.get(n) if n in icons else None) or db_icon.lower() or icons.get(re.sub(r' \(.*\)$', '', n)) or more.get(n)
        path = f'../images/icons/{ic}.jpg' if ic else None
        if ic and not os.path.exists(path) and files.get(ic, '').startswith('data:image/jpeg;base64,'):
            with open(path, 'wb') as f:
                f.write(base64.b64decode(files[ic].split(',', 1)[1]))
            print('icon written:', path)
        if not ic:
            missing.append(n)
        res[k] = [n, ic or 'inv_misc_questionmark']
    with open('simraid/names.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print(f'simraid/names.json: {len(res)} actions; no icon for: {sorted(set(missing))}')


def write_nohelp(sims_dir, path='simraid/builds.json'):
    """Each build's noHelp in simraid/builds.json (or builds-bis.json): the buffs and debuffs the Raid page's sim can give that can't change
    its damage (GO_NOHELP, run natively in the checkout: about 5 minutes). The page leaves those out of Missing Buffs
    (Hunter's Mark for an Enhancement Shaman, Blood Pact for anyone but a tank...)."""
    pkg = os.path.join(sims_dir, 'sim', 'zznohelp')
    os.makedirs(pkg, exist_ok=True)
    with open(os.path.join(pkg, 'zz_nohelp_test.go'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(GO_NOHELP)
    out = os.path.join(tempfile.mkdtemp(), 'nohelp.json')
    env = dict(os.environ, RAID_NOHELP_BUILDS=os.path.abspath(path), RAID_NOHELP_OUT=out)
    try:
        subprocess.run(['go', 'test', '-tags', 'with_db', '-count=1', '-timeout', '0', '-run', 'TestNoHelp', './sim/zznohelp/'], cwd=sims_dir, env=env, check=True)
    finally:
        shutil.rmtree(pkg)
    found = json.load(open(out, encoding='utf-8'))
    builds = json.load(open(path, encoding='utf-8'))
    for spec, d in sorted(found.items()):
        builds[spec]['noHelp'] = sorted(k for k, v in d.items() if v < 0.1)
        print(f"{spec:22} no help: {', '.join(builds[spec]['noHelp'])}")
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(builds, f, ensure_ascii=False, separators=(',', ':'))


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


def pick_builds(sims_file, builds_dir, tanks, commit, path):
    """Writes path: each DPS spec's top build in sims_file (by average DPS over races at 3 min) from builds_dir, and each
    tank spec's from tanks."""
    sims = json.load(open(sims_file, encoding='utf-8'))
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
        out[spec] = {'build': e['build'], 'tank': v is None,
                     'player': b['player'], 'raidBuffs': b.get('raidBuffs') or {}, 'partyBuffs': b.get('partyBuffs') or {}, 'debuffs': b.get('debuffs') or {}}
        print(f"{spec:22} {e['build']:22} {'tank' if v is None else round(v)}")
    os.makedirs('simraid', exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'{path}: {len(out) - 1} specs, WoWSims {commit}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', required=True)
    ap.add_argument('--tanks')
    ap.add_argument('--no-wasm', action='store_true')
    ap.add_argument('--wasm-only', action='store_true')   # the engine alone, builds.json and names.json left as they are
    ap.add_argument('--nohelp-only', action='store_true')   # builds.json's noHelp lists alone, measured for the builds it has
    ap.add_argument('--bis-only', action='store_true')   # builds-bis.json and names.json alone
    a = ap.parse_args()
    sims_dir, builds_dir = os.path.join(a.work, 'sims'), os.path.join(a.work, 'builds')
    if a.wasm_only:
        return build_wasm(sims_dir)
    if a.nohelp_only:
        write_nohelp(sims_dir)
        return write_nohelp(sims_dir, 'simraid/builds-bis.json')
    # the newest rerun's, never a "-bis" one: that is the raid gear, and the raid sim plays the pre-raid builds
    tanks = a.tanks or sorted((d for d in glob.glob(os.path.join(HARNESS, 'results', '*', 'tankdump')) if not os.path.dirname(d).endswith('-bis')), key=os.path.getmtime)[-1]
    commit = subprocess.run(['git', '-C', sims_dir, 'rev-parse', '--short=7', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()

    if not a.bis_only:
        print('tank builds from', tanks)
        pick_builds('experiment/data/sims.json', builds_dir, tanks, commit, 'simraid/builds.json')
    pick_builds('experiment/data/bis_sims.json', os.path.join(a.work, 'bis', 'builds'), os.path.join(a.work, 'bis', 'tankdump'), commit, 'simraid/builds-bis.json')
    write_names(sims_dir)
    if not a.bis_only:
        write_nohelp(sims_dir)
    write_nohelp(sims_dir, 'simraid/builds-bis.json')

    if not a.no_wasm and not a.bis_only:
        build_wasm(sims_dir)


def build_wasm(sims_dir):
    env = dict(os.environ, GOOS='js', GOARCH='wasm')
    raw = os.path.abspath('simraid/lib.wasm')
    extras = {os.path.join(sims_dir, 'sim', 'wasm', 'zz_foreverinfo.go'): GO_PROGRESS,
              os.path.join(sims_dir, 'sim', 'core', 'buffs', 'zz_foreverinfo_judge.go'): GO_JUDGE,
              os.path.join(sims_dir, 'sim', 'core', 'zz_foreverinfo_timeline.go'): GO_TIMELINE}
    # the engine's own files, changed for the build only, then restored: (file, text, replacement), each text found once
    # - WoWSims panics once a unit has 200 auras (a guard against registering one every iteration). In a raid the boss
    #   holds every player's debuffs and DoTs, one aura per spell rank, so 20 players pass 200 while the sim is set up
    # - the raid's Judgements (Paladins not simmed) rotate over the targets instead of sitting on all of them (GO_JUDGE)
    # - the DPS Over Time chart's hooks (GO_TIMELINE): every hit's damage, each fight's end, each run's start
    patches = [('sim/core/aura.go', 'len(at.auras) > 200', 'len(at.auras) > 5000'),
               ('sim/core/spell_result.go', 'spell.SpellMetrics[result.Target.UnitIndex].TotalDamage += result.Damage',
                'zzDamage(sim, spell, result); spell.SpellMetrics[result.Target.UnitIndex].TotalDamage += result.Damage'),
               ('sim/core/sim.go', 'sim.CurrentTime = sim.Duration', 'sim.CurrentTime = sim.Duration; zzDone(sim)'),
               ('sim/core/sim.go', 't0 := time.Now()', 't0 := time.Now(); zzTimelineReset()')] + [
        ('sim/core/buffs/drivers.go', f'core.MakePermanent(NewSpellDataJudgementOf{j}Aura(target, false, 0))',
         f'rotateJudgement(NewSpellDataJudgementOf{j}Aura(target, false, 0))') for j in ('Light', 'Wisdom')] + [
        ('sim/core/buffs/debuffs.go', 'core.MakePermanent(NewSpellDataJudgementOfTheCrusaderAuraRank(target, rank))',
         'rotateJudgement(NewSpellDataJudgementOfTheCrusaderAuraRank(target, rank))')]
    saved = {}
    for rel, was, now in patches:
        path = os.path.join(sims_dir, *rel.split('/'))
        if path not in saved:
            with open(path, encoding='utf-8', newline='') as f:
                saved[path] = f.read()
        with open(path, encoding='utf-8', newline='') as f:
            text = f.read()
        if text.count(was) != 1:
            for q, t in saved.items():
                with open(q, 'w', encoding='utf-8', newline='') as f:
                    f.write(t)
            sys.exit(f'{rel}: {was!r} not found once; update sync_raidsim.py')
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text.replace(was, now))
    try:
        for path, text in extras.items():
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
        subprocess.run(['go', 'build', '-trimpath', '-tags', 'with_db', '-ldflags', '-w -s', '-o', raw, './sim/wasm/'], cwd=sims_dir, env=env, check=True)
    finally:
        for path in extras:
            if os.path.exists(path):
                os.remove(path)
        for path, text in saved.items():
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.write(text)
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
