# Theme Color Placement Guide

## Where each color should be used

### Background Layers
- **canvas**: the bottom-most background (main page background)
- **surface**: background of cards and panels
- **surfaceMuted**: secondary areas, disabled areas
- **surfaceRaised**: raised elements (modals, dropdowns, popovers)
- **surfaceOverlay**: the top-most overlay (tooltips, context menus)

### Text Hierarchy
- **ink**: primary text (titles, important content)
- **inkSoft**: secondary text (descriptions, subtitles)
- **inkMuted**: hint text, placeholder, labels
- **inkDisabled**: text in the disabled state

### Borders
- **border**: general borders (cards, containers)
- **borderSubtle**: subtle dividers, dividers
- **borderStrong**: strong borders (important containers, active state)
- **borderFocus**: border of an input in the focus state

### Sidebar
- **sidebar**: sidebar background
- **sidebarSurface**: cards/areas inside the sidebar
- **sidebarText**: sidebar text
- **sidebarItemHover**: hover background of nav items
- **sidebarItemActive**: active/selected background of nav items

### Accent (brand color)
- **accent**: primary buttons, links, active state
- **accentHover**: primary button hover
- **accentActive**: primary button clicked/pressed
- **accentSoft**: secondary button background, selected-state background
- **accentSoftHover**: secondary button hover

### Status Colors
Every status has:
- **primary**: the status main color (badge, icon)
- **soft**: the status background (badge bg, alert bg)
- **border**: the status border (alert border, badge border)

Statuses include:
- **success**: success, done, green state
- **error**: error, failure, red state
- **running**: running, blue state
- **warning**: warning, yellow state
- **pending**: waiting, queued
- **queued**: in the queue

### Components

#### Buttons
- **buttonPrimary**: primary button (CTA)
- **buttonSecondary**: secondary button
- **buttonGhost**: transparent button (ghost button)

#### Cards
- **cardBg**: card background
- **cardBorder**: card border
- **cardHover**: card hover background
- **cardShadow**: card shadow

#### Inputs
- **inputBg**: input background
- **inputBorder**: input border
- **inputFocus**: input focus border
- **inputPlaceholder**: placeholder text color

#### Tables
- **tableHeaderBg**: table header background
- **tableRowHover**: table row hover background
- **tableRowSelected**: table row selected background
- **tableBorder**: table border

#### Badges/Chips
- **badgeNeutralBg**: neutral badge background
- **badgeNeutralText**: neutral badge text

### Shadows & Overlays
- **shadowSm**: small shadow (subtle elevation)
- **shadowMd**: medium shadow (cards, dropdowns)
- **shadowLg**: large shadow (modals)
- **overlayBg**: overlay background
- **backdrop**: full-screen backdrop (modal background)

## Usage principles

1. **Clear hierarchy**: from canvas -> surface -> surfaceRaised, every layer must be visibly distinct
2. **Clear states**: every interactive state (hover, active, focus, disabled) must have a corresponding color
3. **Consistency**: elements of the same type use the same color pattern
4. **Accessibility**: ensure enough contrast between text and background (WCAG AA)
5. **Theme switching**: all colors go through CSS variables and update automatically when the theme switches