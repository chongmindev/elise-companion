# Design

Notes on how the Elise Companion should look. A proper UI design comes later; this file
records what is decided so far.

## Colors

Elise-related UI uses two main colors:

| Color | Hex |
|---|---|
| Deep crimson | `#650621` |
| Near-black violet | `#16121E` |

How the site uses them (dark only, no light mode):

- **`#16121E`**: page background.
- **`#650621`**: fills with light text on top: the top bar, buttons, the highlighted row in
  the champion picker.
- **`#E8718E`** (the crimson lightened): links and accent text. `#650621` itself is too dark
  to read as text on `#16121E` (contrast 1.4:1); this tint is 6.3:1.

Supporting colors, picked to read on `#16121E`. They're in `src/elise/ui/static/style.css`
and open to change:

| Use | Hex |
|---|---|
| Text / muted text | `#EDE8F2` / `#A69CB3` |
| Cards / lines | `#201A2B` / `#362C44` |
| Your team / enemy team | `#60A5FA` / `#F87171` |
| Human / spider form rings | `#A78BFA` / `#FB7185` |
| 1v1 "you win" | `#4ADE80` |
| Unverified badge | `#FCD34D` on `#3D2A08` |

## Not decided yet

- Type, spacing and layout.
- Light mode, if any.
