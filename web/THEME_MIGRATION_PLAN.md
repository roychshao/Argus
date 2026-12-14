# Theme System Migration - Option B

## Decision
Roy chose Option B: use the new themes-new.ts (the complete interface with 134 fields) and re-implement the complete color configuration for all 9 themes.

## Advantages of the new interface
- **134 fields** vs the old 73
- 5 background layers (canvas → surface → surfaceMuted → surfaceRaised → surfaceOverlay)
- 4 text layers (ink → inkSoft → inkMuted → inkDisabled)
- 4 border layers (border → borderSubtle → borderStrong → borderFocus)
- Complete status colors (a trio per status: primary/soft/border)
- Component-specific colors (buttons, cards, inputs, tables, badges)
- Complete interactive states (hover/active/focus)
- Shadows and overlays

## Implementation plan

### File structure
```
web/src/
├── themes-new.ts           # new interface definition + applyTheme function
├── themes/
│   ├── gruvbox-dark.ts     # ✅ done
│   ├── tokyo-night.ts      # todo
│   ├── nord.ts             # todo
│   ├── everforest.ts       # todo
│   ├── kanagawa.ts         # todo
│   ├── solarized-osaka.ts  # todo
│   ├── monokai-pro.ts      # todo
│   ├── dracula.ts          # todo
│   └── one-dark.ts         # todo
└── index.ts                # exports all themes
```

### What each theme needs
- 134 color fields (full implementation)
- Based on the original color schemes (Gruvbox, Tokyo Night, Nord, etc.)
- Every color has a clear purpose (see THEME_COLOR_GUIDE.md)

## Current progress
- ✅ Created the new interface (themes-new.ts)
- ✅ Created the docs (THEME_COLOR_GUIDE.md, THEME_REDESIGN_SUMMARY.md)
- ✅ Completed the first theme (gruvbox-dark.ts)
- ⏳ 8 themes still to complete

## Next steps
1. Complete the color configuration for the remaining 8 themes
2. Create index.ts exporting all themes
3. Update the existing themes.ts to use the new system
4. Test the visual appearance of all themes