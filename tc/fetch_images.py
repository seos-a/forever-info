"""Download any icon the site needs but the repo doesn't have yet (new talents or spells from a data sync).

Run from inside tc/ after build.py:  py fetch_images.py
Reads ../web/image-list.txt ("url|local path" lines) and fetches each missing file into the repo root.
What can't be downloaded is also added to ../needs-a-look.md, which the daily job puts at the top of its pull request.
"""
import os, urllib.request

def main():
    got, failed = [], []
    for line in open('../web/image-list.txt', encoding='utf-8'):
        if '|' not in line: continue
        url, path = line.strip().split('|', 1)
        dest = os.path.join('..', path)
        if os.path.exists(dest): continue
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(req, timeout=30).read()
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            open(dest, 'wb').write(data); got.append(path)
        except Exception:
            failed.append(path)
    for p in got: print(f'new image: {p}')
    for p in failed: print(f'could not download: {p}')
    if not got and not failed: print('no new images')
    if failed:
        with open('../needs-a-look.md', 'a', encoding='utf-8', newline='\n') as f:
            f.write('### Icons that could not be downloaded\nThe pages that use them show an empty slot until they are added.\n\n'
                    + '\n'.join(f'- {p}' for p in failed) + '\n')

if __name__ == '__main__':
    main()
