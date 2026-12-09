# Square native transfusion surfaces

These code-drawn UI textures provide the flat, square-cornered panel, card,
button and tab surfaces of the transfusion menu. They do not replace ACM's body
map, IV/IO overlays, or medical item icons.

Each profile has nine 64 × 64 power-of-two PAA pieces, in this order:
`tl`, `top`, `tr`, `left`, `center`, `right`, `bl`, `bottom`, `br`.
Use the native path `\acm_extended\ui\transfusion\<profile>_<part>_ca.paa`.

Every slice is opaque and square. Fills follow ACM's own medical menu. Only the
`window`, `popup` and selected profiles carry a hairline border (9/64 of a
slice, about 1 px at 1080p). Selection is an accent bar (18/64, about 2 px): on
the left edge for `selected`, `piggyback` and `piggyback_selected`, and along
the bottom for `tab_selected`. Stretch edge pieces only parallel to their
borders and the center in both directions. Static picture controls must be
disabled so they cannot capture medical input.

Profiles are `window`, `panel`, `button`, `selected`, `tab`, `tab_selected`,
`popup`, `piggyback`, `piggyback_selected`, and `dropdown`. State changes reuse
the same controls and replace their textures.

`dropdown` is the one recessed profile: the drawer of actions under a bag card.
It is the resting card material with no hairline; the card's shadow fades out
over its top slice instead.

The same generator writes four 32 × 32 white glyphs for the per-card buttons:
`icon_play_ca.paa`, `icon_pause_ca.paa`, `icon_more_ca.paa` and
`icon_less_ca.paa`. The button tints them, so they carry no color of their own.

Regenerate with Pillow and HEMTT:

```sh
python tools/generate_transfusion_chrome.py --hemtt /path/to/hemtt
```

Optional `--png-output /path/to/inspection` writes PNG copies outside the addon.
The JSON manifest records the palette and SHA-256 of every generated PAA.
