"""Run after build.py and the copying to the root, before committing: builds once more and compares every page and data
file, byte for byte, with the ones about to be published. The build gives the same bytes every time, so a difference is a
file not copied over, or one damaged on the way: on Dec 24, 2026 this PC's faulty memory changed one character of
sims-builds.json, and the live Sims page couldn't load its pre-raid breakdowns until it was repaired."""
import glob, json, os, subprocess, sys
import check_racials
r = subprocess.run([sys.executable, 'build.py'], capture_output=True, text=True, encoding='utf-8')
print(r.stdout.strip()[-300:])
if r.returncode: sys.exit(r.stderr[-1500:])
rd = lambda p: open(p, 'rb').read().replace(b'\r\n', b'\n')
bad = []
pairs = [(f, '../' + os.path.basename(f)) for f in glob.glob('../web/*.html') + glob.glob('../web/*.json')]
pairs += [(f, '../simraid/' + os.path.basename(f)) for f in glob.glob('../web/simraid/*') if os.path.isfile(f)]
for a, b in pairs:
    if not os.path.exists(b) or rd(a) != rd(b): bad.append(b)
for f in glob.glob('../*.json') + glob.glob('**/*.json', recursive=True):
    try: json.loads(rd(f))
    except ValueError as e: bad.append(f'{f}: {e}')
print(len(pairs), 'files compared; different or damaged:', bad)
rac = check_racials.check()   # the racials text for crawlers says what the page shows
print('racials text:', '\n'.join(rac) or 'matches the page')
sys.exit(1 if bad or rac else 0)
