# Theme System Redesign Summary

## Problem
Roy pointed out: "a theme uses too few colors and does not consider which color fits where"

## Solution

### 1. Complete color hierarchy system

**Background layers (5)**
- `canvas`: the bottom-most page background
- `surface`: main container background (cards, panels)
- `surfaceMuted`: secondary areas (disabled sections)
- `surfaceRaised`: raised elements (modals, dropdowns)
- `surfaceOverlay`: top-most overlay (tooltips)

**Text hierarchy (4)**
- `ink`: primary text (titles, important content)
- `inkSoft`: secondary text (descriptions, subtitles)
- `inkMuted`: hint text (labels, placeholders)
- `inkDisabled`: disabled-state text

**Border hierarchy (4)**
- `border`: general borders (cards, containers)
- `borderSubtle`: subtle dividers (dividers)
- `borderStrong`: strong borders (important containers)
- `borderFocus`: Focus border (inputs)

### 2. Complete status color system

Every status has a trio:
- **primary**: the status main color (badge, icon, text)
- **soft**: the status background (badge bg, alert bg)
- **border**: the status border (alert border, badge border)

Statuses include:
- `success`: success, done
- `error`: error, failure
- `running`: in progress
- `warning`: warning
- `pending`: waiting
- `queued`: in the queue

### 3. Component-specific colors

**Buttons**
- `buttonPrimary` + hover/active states
- `buttonSecondary` + hover state
- `buttonGhost` + hover state

**Cards**
- `cardBg`, `cardBorder`, `cardHover`

**Inputs**
- `inputBg`, `inputBorder`, `inputFocus`, `inputPlaceholder`

**Tables**
- `tableHeaderBg`, `tableRowHover`, `tableRowSelected`

**Badge/Chip**
- `badgeNeutralBg`, `badgeNeutralText`

### 4. Complete interactive states

- Sidebar: `sidebarItemHover`, `sidebarItemActive`
- Accent: `accentHover`, `accentActive`, `accentSoftHover`
- All status colors have complete interactive states

### 5. Shadows and overlays

- `shadowSm`, `shadowMd`, `shadowLg`: three-level shadows
- `overlayBg`, `backdrop`: overlay and backdrop

## Usage principles

1. **Clear hierarchy**: every layer must be visibly distinct, from bottom to top
2. **Clear states**: every interactive state has a corresponding color
3. **Consistency**: elements of the same type use the same color pattern
4. **Accessibility**: ensure enough contrast (WCAG AA)
5. **Theme switching**: all colors through CSS variables

## Next steps

1. Implement the complete color configuration for each theme (gruvbox-dark, tokyo-night, nord, etc.)
2. Update the CSS to use these new color variables
3. Make sure all components use the correct colors
4. Test the visual appearance of all themes