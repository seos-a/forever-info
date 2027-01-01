# The 2008 frame and the main page's look

Read this before changing layout or styling on any page. The owner chose nearly everything here from mockups or by
looking, so check with them before undoing one.

## The frame

Every page but the home page wears the 2008 worldofwarcraft.com frame (owner, Dec 6, 2026). Its exact images are in
`images/oldsite/`, from the Wayback Machine's copy of 16 May 2008. It lives in `tc/experiment.py`:

- `OLDFRAME_CSS`: the style. `OLDFRAME_HEAD_CSS` (the content width) goes in each page's head, because the pages draw while
  loading, before `OLDFRAME_CSS` applies (Census once fitted its bar labels to the old 1200px).
- `oldframe(here, pages, own, cur)`: the markup. `here`: this page's value in the search picker; `own`: the id of the
  page's own search box; `cur`: this page's address, left out of the gold links.
- `OLDFRAME_JS`: the top search. It is a plain Python string: **no backslashes in it, so no regex escapes**.
- The frame's paths are absolute (`/images/oldsite/...`), so the 404 page can use it at any depth.

From the top: the blue bar with gold links (ForeverInfo.io, Census, Raid, Sims, less the page you're on), the leather,
spikes and iron (`page-bg-top.jpg`'s top 58px, without the fel-green band) with the search box and page picker, gryphons at
the iron's ends from 1160px (owner, Dec 7, 2026), the content starting on the iron. At the bottom: the iron strip, the
old footer (Online Privacy Policy | Legal Documents | Policies, "©2026 Forever Info Entertainment"), the version stamp, the
theme buttons and the red Home button. The content is `--of-w` wide (1000px; the main page 855px from 1181px up) and its
last box ends on the bottom iron. The main page's own disclaimer line is hidden: Legal Documents has it. The Burning Crusade statue stands left of the content from 1480px (not on the main page). Phones: the blue bar
only, its links centred (owner, Dec 26, 2026), fixed at the top (iOS 26 Safari otherwise blurs its links).

**The top search**: on Raid it drives the page's own spell search (hidden on desktop); picking another page clears its
highlights. Talents / Spellbook / Racials list matches from `search-index.json` (written by `build.py`: every talent,
spellbook spell, racial trait and Priest racial spell; loaded once). Every word typed must be in the name, class, tree or
text; name matches first; up to 30. A pick opens the page in a new tab, the name left in localStorage `ofSearch`
({page, q, pick, t}), which `template2.html` reads after `route()`. Not in the address: the main site reads a #hash as an
old link.

**The theme buttons** (Alliance, Horde, Hallow's End; localStorage `theme` = `a` / `h` / `w`) are on every page but the
home page, bottom left over the version stamp. **Phones (up to 820px) have no themes**: no buttons, and always the default look, whatever
is saved (owner, Dec 26, 2026). On Sims, Census and Raid they come
from `experiment.theme_buttons()` (owner, Dec 21, 2026) and Hallow's End brings the graveyard background
(`HALLOW_BG` / `HALLOW_JS`).

**Tooltips on touch screens** (owner, Dec 24, 2026: a tapped filter's tooltip stayed over the page): a tap on a button only does
what the button does, holding it shows its tooltip; a bar or cell shows its on a tap, and a second tap, a tap anywhere else or a
scroll closes it. Sims and Census: `experiment.TOUCH_JS`; the main page and Raid have their own.

**Every page appears all at once** (owner, Dec 25, 2026: the parts came one by one): only the background shows until the
scripts have run and the frame's and page's pictures are here, 3 seconds at most (`experiment.hold`, which `build.py` puts in every page).
A new frame picture goes in `_HOLD_IMG`; a page adds anything else worth waiting for to `window.holdFor` (Census: its graph's points).

**Small pages** (owner, Dec 25, 2026: faster loading with nothing looking different). The background is one file for every page,
`images/bg.jpg` (`experiment.SITE_BG`); don't embed it, or other big pictures, in a page. The main pages leave out what most
visits never open: the spellbook, Class Changes and Advanced tooltips are `spells.json`, `changes.json` and `adv-tips.json`
(`PARTS` in `build.py`; `need` / `whenHere` in `template2.html`), loaded once the page is idle, or at once when a section asks;
`/spellbook` and `/changes` preload theirs and appear with it. So `SB`, `CHANGES` and `ADV` are null at first: code that reads them must allow for
that. The cobweb and Hallow's End pictures are files in `images/`.

**Text for crawlers** (owner, Dec 30 and 31, 2026; every page with data but the home page).
Many AI crawlers don't run JavaScript, and the main pages are filled in by it. So `build.py` puts the content in the page as
plain HTML too (`with_text`), from the same data and in the words the page shows, no wording of its own but two labels the owner
asked for: `racials_text()` has every race's classes, traits and Priest racial spells, the two Skyborne marked (Alliance) and (Horde);
`talents_text()` a class's own talents by tree, or Legacy's, as the tooltip at full rank, marked (top rank); `spellbook_text()` every
class's spellbook tabs as they open (each spell at its top rank, with its tooltip); `changes_text()` the updates in each class's menu, each
as it opens. That menu counts a month back from the visitor's date, the text from the newest census refresh (`CHG_DAY`), so it moves on
daily and a rebuild still gives the same page: **`changes.html` changes by itself on a day an update leaves the month; publish it**.
A change to `tipHTML`, `traitRow`, `showRacials`, `sbEntries`, `sbTipFor`, `showChanges` or `chgRow` in `template2.html` goes there too: `check_build.py` fails when they differ (`check_text.py` opens the
page in an unseen Chrome or Edge and compares). Nobody with JavaScript sees it: a script in the head hides it before anything is
drawn, and one right after it removes it before the page's own script starts. With JavaScript off it shows, on purpose: some
crawlers skip hidden text and `<noscript>`.
The Census, Raid and Sims pages have theirs from `tc/pagetext.py`, worked out as those pages' own scripts do it, at the end of `#dash-root`: `census()` the page as it
opens and the All Race/Class Combinations list; `raid()` what each spec brings and every buff, debuff and utility spell, as the tooltips say it, with About the
Data (which the page's script fills in); `sims()` the three tabs as they open (pre-raid, all races, 1 target, all fight lengths; every tank measure; both raid
sizes on Healing; every raid in Sims vs Logs). Not in it: the Census graph, regions and level 60 view, Raid BiS, 2 to 5 targets but for the ranking, Sim Results by Build
and the breakdowns. **A change to how those pages work out, round or word a figure goes in `pagetext.py` too**; `check_build.py` says where they differ. For the Sims page
that check needs the internet (d3 comes from its CDN).

**Page buttons are real links** (owner, Dec 31, 2026: Google had never crawled the class pages, `/legacy` or `/raid`). The class buttons
(sidebar, phones' picker, the home page's icons), the Quick Info buttons and the home page's three links are `<a href="/rogue">` in the HTML
itself: the classes from `CLASS_LINKS` in `build.py`, the rest in `template2.html`. `pageLink` makes a plain click open the page
without a reload, leaves Ctrl, Cmd, Shift and the middle button to the browser, and lets the space bar press them; the page shown has
`aria-current="page"`, which draws the highlight. The phones' tabs are links too, made by the script, but for Talents. The pickers inside Racials,
Spellbook and Class Changes stay buttons: they change what the page shows. Each click on a page button that opens another page adds a browser history step (`visit`), so Back and Forward go
through the pages viewed and a class gets back the points and Talent Order it had; the page already shown, points and what is picked inside a
page add none (owner, Dec 31, 2026). `check_text.py` fails when a main page lacks one of the links.

**Christmas season** (`tc/christmas.js`, put in every page by `build.py`; owner, Dec 25, 2026): snow, and a string of lights along the
top and bottom iron bars (owner's mockup). Both show every year from Dec 15 to Jan 2,
both days included, on US Eastern time for everyone (owner, same day). The snow is small hard-edged pixel flakes and falls behind the
boxes, on phones faintly in front of them. The lights look like an old GIF (pixels, few colours),
with fat, black-outlined cartoon bulbs pointing every way and a steady glow, no blinking; they reach the bar's top edge, and pass under the search box and the Sims role box, so no bulb is behind one (owner, same day).
The cord is one plain dark green and hangs from uneven hooks, sagging as a real one, not in even waves (owner, same day).
They hide where the bars do: the home page and phones. With the device's reduced
motion setting on there is no snow. The snow is drawn in a worker, a thread of its own, so it keeps falling while the page is
busy (owner, same day); a browser without `OffscreenCanvas` draws it in the page.
Snow also settles on the bottom iron bar, under the lights, and on the statue's ledges (owner, Jan 1, 2027): slowly, full after 8 minutes
(`SETTLE`), then no more. It goes on from page to page (sessionStorage `snowT`) and starts over in a new tab. The ledges (`LEDGES`) are traced by hand
from `statue-full.jpg`: trace them again if that picture changes. None on phones, the home page or with reduced motion.

## The main page (`tc/template2.html`)

Its frame rules are the last block of the template's style (`/*OFCSS*/` is where `build.py` puts `OLDFRAME_CSS`); `build.py`
puts the frame's markup first in the body and `OLDFRAME_JS` before the page's script.

**The home page** keeps its look from before the frame (owner, Dec 6, 2026): the logo and class icons on the forest, no
blue bar, iron or search. Census, Raid and Sims are links under the class icons (owner, Dec 7, 2026), alphabetical. **Nothing
in its bottom corners** (owner, Dec 11, 2026): no theme buttons, stamp, footer, red button or murloc.

**The other sections**, the owner's choices:

- No logo over the top iron (a small one over the sidebar was tried and removed, Dec 7, 2026). The gold ForeverInfo.io link
  goes home.
- The logo's two murlocs stand on the Classes box's title, over the top iron (owner, Dec 12, 2026): the green and red one
  left and a little larger, the blue one right, side by side as in the owner's mockup, all in sunglasses since Dec 21,
  2026. The sidebar is lowered 64px for them; the talent trees still start on the iron. Hallow's End has the dark pair,
  unarmed.
- No statue on the main pages (owner, Dec 31, 2026): it never had room on the talent pages, and looking for that room moved the
  sidebar at every click. Raid, Sims and Census keep theirs.
- A talent click must not animate `transform` or restyle the sidebar: either makes the browser build new layers for the whole
  talent area, and Opera GX showed them half drawn, a flicker in straight-edged blocks (Dec 31, 2026). So the press effect on
  a talent is instant.
- No Build Code box: the address is the build. Copy Link stands by Reset All, as on Raid.
- Desktop: the status bar is the sidebar's Talent Info box under Quick Info (Legacy Info on Legacy; `#infoGrp`; owner,
  Dec 7, 2026: the wide bar wrapped badly on narrower windows). Phones keep it over the trees. Its rows are the Classes
  buttons' size, words gold and numbers white. Talented is set with + and − buttons (`.tal-step`, that order; owner,
  Dec 7, 2026), the dropdown kept hidden and holding the value; no icon, so they have room; hovering shows the Legacy
  talent's tooltip at that rank. The + / − and each tree's reset x are 13px on screen (owner, Dec 22, 2026).
- Copy Link says "Copied" on the button itself for two seconds, with no line of text under it (owner, Dec 31, 2026).
- The top Search button, Copy Link and Reset All are the plain red of Raid / Sims / Census whatever the theme (owner,
  Dec 6 and 7, 2026).
- The Legacy trees are as big as the class trees (owner, Dec 12, 2026).
- From 1181px the talent area is centred on the page (under the footer) with the sidebar off its left side and an empty
  column as wide on the right, so the top search ends on its right edge. Narrower, the sidebar and talent area are centred
  together in 1000px.
- The picker follows the section shown (`ofSetHere`, from a MutationObserver on `#app`'s `hidden` / `data-mode`; Legacy and
  Class Changes add an option of their own while shown). That option drives the sidebar's search box, hidden on desktop,
  whose results (`#searchInfo`) are moved under the top box (`.of-drop`; back in the sidebar under 821px). Another option
  lists `search-index.json` and opens the pick in this tab (`window.ofGo`: pushState, `route()`, then `ofApply`).
- Talent Order: folded until the first talent is picked, always folded at first on phones and for a build opened from the
  Sims page (told by `document.referrer`).
- The desktop page is drawn at a zoom of .684 (`.frame`): sizes in its rules are divided by it to come out in screen
  pixels.

**Tooltips** (`.tip`) wear the Sims / Census / Raid frame everywhere (owner, Dec 12, 2026): 2px grey between black rings,
10px text on desktop.

**Advanced tooltips** (owner, Dec 22, 2026): one switch in the Talent Info box and one beside "Show All Spell Ranks", saved as
localStorage `advTips`. A talent or spell with nothing in the client files shows no section (owner, same day). The rows come
from `tc/formulas.json` ([data-sync.md](data-sync.md)).

## Raid, Sims and Census

`experiment.CSS`, then `experiment.SKIN` after each page's own styles: the main site's look, Verdana, near-black boxes with a
thin gold trim, gold titles, red / iron switches. **Keep them free of the Claude dashboard's warm greys, white pills and
token names.** Red buttons are flat with a gold frame (owner, Dec 6 and 7, 2026: a raised edge looked doubled).
On phones and touch screens the red and iron buttons are plain colours, not gradients (`--btn-red`, `--btn-iron`): an iPhone coming
back to the page left some switch buttons' gradients undrawn (owner, Dec 26, 2026).

- **Sims**: the role tabs and faction crests stand on the iron in the search box's frame, mirrored and 48px tall, at the
  first box's top-left corner (owner's mockup, Dec 6, 2026); on phones they stand on their own over the first box, no title
  box (owner, Dec 12, 2026).
- Every breadcrumb's › is one size (owner, Dec 14, 2026).

## 404 and footer pages

`404.html` (from `tc/page404.html`; GitHub Pages shows it for any address that doesn't exist) is styled after the Burning
Crusade-era WoW site's: a red-bar parchment panel inside the frame. It sends section addresses with a slash after them
(`/rogue/`, `/sims/`, `/spellbook/rogue/human`) to the right page. `privacy.html`, `legal.html` and `policies.html` (a joke
code of conduct) come from `tc/pageinfo.html` with their text in `tc/pages/<name>.html`; `legal.html` holds the credits and
disclaimers (Blizzard, Wowhead, WoWSims, Raider.IO, wago.tools, Warcraft Logs). `build.py`'s `_framed()` puts both in the
frame and writes them straight to the repo root.
