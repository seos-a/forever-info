# Raid Composition: what to check

The page's stacking notes come from `raidcomp.json` (each category's `note`). Below is only what is still unproven, carried
over from Classic or a best guess; each is worth a quick question in the class Discords. When one is answered, fix its
`note` and take it off this list.

## Still open

1. **Hunter's Mark**: still one per target?
2. **Stamina / All Stats / Attack Power / Mana Regen**: assumed to stack the Classic way (Blood Pact with Prayer of
   Fortitude; Kings with Gift of the Wild; Battle Shout or Furious Howl with Blessing of Might; Wisdom with Mana Spring and
   Mana Tide).
3. **Resistances**: an aura and a totem (or Prayer of Shadow Protection, Aspect of the Wild) of the same school treated as
   not stacking, Gift of the Wild stacking with both.
4. **Inspiration and Ancestral Healing** treated as not stacking.
5. **Prayer of Spirit and Dark Inspiration** believed to stack.
6. **Two Paladins' Judgements of the Crusader** believed not to stack.
7. **Curse of Tongues and Sonic Blast** believed not to stack.
8. **Thorns and Retribution Aura** assumed to stack.
9. **Touch of Weakness**: does it share the one melee attack power reduction with Demoralizing Shout and the others?
10. **Grace of Air and Windfury from one Shaman**: both are Air totems, one at a time in Classic. The raid sim gives a raid
    with a single Shaman both.
11. **Personal debuffs left out**: Forever reworded Shadow Weaving, Improved Shadow Bolt, Improved Scorch, Winter's Chill
    and Stormstrike so they only help the caster ("from you", "your Cone of Cold", "can no longer be consumed by other
    players"), so they aren't on the page. Correct?

## How the page counts

- **Pets**: hunter and warlock pet abilities count for every Hunter / Warlock, marked with the paw. In a real raid each
  one brings a single pet (Imp for Blood Pact or Felhunter for Paranoia / Spell Lock / Devour Magic...).
- **Totems, auras**: a Shaman is listed with every totem it can drop and a Paladin with every aura and Blessing. Under a
  group, the party-only ones a caster runs one of at a time are one framed set (`choose` in `raidcomp.json`).
- **Talents**: a talent counts for its own tree's spec. The other two specs are named in its tooltip as "could talent into
  it" when it sits on rows 1-4 of its tree, since 31 points in their own tree leave 20, enough for a row-4 talent (15
  points + 1). Rows 5-7 (Leader of the Pack, Moonkin Form, Power Infusion...) stay with their own spec.
- **Group icons** under each group: the party-only effects in `raidcomp.json`'s `party`. Windwall, Grounding and the
  cleansing totems, also party-only, are left out on purpose. Raid-wide buffs aren't repeated per group.
- **Not on the page**: Lightwell and Portal of Summoning (`spellbook.py` drops them: no trainer), Hunter tracking spells,
  mage portals and teleports, healing spells in general.
