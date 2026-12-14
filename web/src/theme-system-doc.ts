/**
 * Complete Theme Color System
 *
 * Design principles:
 * 1. Each theme needs ~150-200 color values
 * 2. Every color has a clear purpose
 * 3. Complete hierarchy system (background, text, borders)
 * 4. Complete status colors (a trio for each status)
 * 5. Component-specific colors
 * 6. Complete interactive states
 */

// This file will contain the complete color definitions for all themes
// Each theme needs to implement the complete ThemeConfig interface

export const themeDocumentation = `
# Complete Theme Color System

## Color categories and purposes

### 1. Background layers — 5 layers
- canvas: the bottom-most page background
- surface: main containers — cards, panels
- surfaceMuted: secondary areas — disabled sections
- surfaceRaised: raised elements — modals, dropdowns
- surfaceOverlay: top-most layer — tooltips, popovers

### 2. Text hierarchy — 4 layers
- ink: primary text — titles, important content
- inkSoft: secondary text — descriptions, subtitles
- inkMuted: hint text — labels, placeholders
- inkDisabled: disabled-state text

### 3. Border hierarchy — 4 layers
- border: general borders — cards, containers
- borderSubtle: subtle dividers
- borderStrong: strong borders — important containers
- borderFocus: focus border — inputs

### 4. Status colors — 6 statuses x 3 = 18 colors
Every status has:
- primary: status main color
- soft: status background
- border: status border

Statuses:
- success — done
- error
- running — in progress
- warning
- pending — waiting
- queued — in queue

### 5. Component-specific colors
- Buttons: primary, secondary, ghost — each with hover
- Cards: bg, border, hover
- Inputs: bg, border, focus, placeholder
- Tables: header, row hover, row selected
- Badge: neutral bg, neutral text

### 6. Shadows and overlays
- shadowSm, shadowMd, shadowLg — three-level shadows
- overlayBg, backdrop

## Complete color count per theme
Estimated per theme: 150-200 color values
`
