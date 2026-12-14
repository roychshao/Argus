/**
 * Gruvbox Dark Theme - Complete Color System
 * 
 * Based on the Gruvbox original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/morhetz/gruvbox
 */

import type { ThemeConfig } from '../themes-new';

export const gruvboxDark: ThemeConfig = {
  name: 'gruvbox-dark',
  description: 'Gruvbox dark with gray background, warm and colorful but not too bright',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#282828',           // Bottom layer: hard dark
  canvasRgb: '40 40 40',
  surface: '#3c3836',          // Second layer: dark0 (soft)
  surfaceRgb: '60 56 54',
  surfaceMuted: '#32302f',     // Third layer: dark0_hard
  surfaceMutedRgb: '50 48 47',
  surfaceRaised: '#504945',    // Fourth layer: dark1 (raised element)
  surfaceRaisedRgb: '80 73 69',
  surfaceOverlay: '#665c54',   // Fifth layer: dark2 (top layer)
  surfaceOverlayRgb: '102 92 84',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#ebdbb2',              // Primary text: light4
  inkRgb: '235 219 178',
  inkSoft: '#d5c4a1',          // Secondary text: light3
  inkSoftRgb: '213 196 161',
  inkMuted: '#a89984',         // Hint text: light2
  inkMutedRgb: '168 153 132',
  inkDisabled: '#7c6f64',      // Disabled text: light1
  inkDisabledRgb: '124 111 100',

  // ============================================
  // Borders
  // ============================================
  border: '#504945',           // General border: dark1
  borderRgb: '80 73 69',
  borderSubtle: '#3c3836',     // Subtle divider: dark0
  borderSubtleRgb: '60 56 54',
  borderStrong: '#665c54',     // Strong border: dark2
  borderStrongRgb: '102 92 84',
  borderFocus: '#83a598',      // Focus border: blue (gruvbox blue)
  borderFocusRgb: '131 165 152',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#1d2021',          // Sidebar background: dark hard
  sidebarRgb: '29 32 33',
  sidebarSurface: '#3c3836',   // Sidebar inner area: dark0
  sidebarSurfaceRgb: '60 56 54',
  sidebarText: '#ebdbb2',      // Sidebar text: light4
  sidebarTextRgb: '235 219 178',
  sidebarItemHover: '#3c3836', // Nav item hover: dark0
  sidebarItemHoverRgb: '60 56 54',
  sidebarItemActive: '#504945', // Nav item active: dark1
  sidebarItemActiveRgb: '80 73 69',

  // ============================================
  // Accent (brand color - Gruvbox uses orange as primary)
  // ============================================
  accent: '#ebdbb2',           // Primary color: light4 (beige/cream) - comfortable, not eye-straining
  accentRgb: '235 219 178',
  accentHover: '#d65d0e',      // hover: darker orange
  accentHoverRgb: '214 93 14',
  accentActive: '#b85c0a',     // active: even darker
  accentActiveRgb: '184 92 10',
  accentSoft: '#504945',       // Soft background: dark1
  accentSoftRgb: '80 73 69',
  accentSoftHover: '#665c54',  // Soft background hover: dark2
  accentSoftHoverRgb: '102 92 84',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Gruvbox bright_green */
  success: '#b8bb26',
  successRgb: '184 187 38',
  successSoft: '#3c3836',      // Use dark0 as background
  successSoftRgb: '60 56 54',
  successBorder: '#98971a',    // neutral_green (border)
  successBorderRgb: '152 151 26',
  
  /** Error: Gruvbox bright_red */
  error: '#fb4934',
  errorRgb: '251 73 52',
  errorSoft: '#3c3836',
  errorSoftRgb: '60 56 54',
  errorBorder: '#cc241d',      // neutral_red
  errorBorderRgb: '204 36 29',
  
  /** Running: Gruvbox bright_blue */
  running: '#83a598',
  runningRgb: '131 165 152',
  runningSoft: '#3c3836',
  runningSoftRgb: '60 56 54',
  runningBorder: '#458588',    // neutral_blue
  runningBorderRgb: '69 133 136',
  
  /** Warning: Gruvbox bright_yellow */
  warning: '#fabd2f',
  warningRgb: '250 189 47',
  warningSoft: '#3c3836',
  warningSoftRgb: '60 56 54',
  warningBorder: '#d79921',    // neutral_yellow
  warningBorderRgb: '215 153 33',
  
  /** Pending: use Gruvbox’s gray */
  pending: '#a89984',
  pendingRgb: '168 153 132',
  pendingSoft: '#3c3836',
  pendingSoftRgb: '60 56 54',
  
  /** Queued: use a similar gray */
  queued: '#928374',
  queuedRgb: '146 131 116',
  queuedSoft: '#3c3836',
  queuedSoftRgb: '60 56 54',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#fe8019',
  buttonPrimaryRgb: '254 128 25',
  buttonPrimaryHover: '#d65d0e',
  buttonPrimaryHoverRgb: '214 93 14',
  
  /** Secondary button: use surface */
  buttonSecondary: '#3c3836',
  buttonSecondaryRgb: '60 56 54',
  buttonSecondaryHover: '#504945',
  buttonSecondaryHoverRgb: '80 73 69',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#3c3836',
  buttonGhostHoverRgb: '60 56 54',
  
  /** Card */
  cardBg: '#3c3836',
  cardBgRgb: '60 56 54',
  cardBorder: '#504945',
  cardBorderRgb: '80 73 69',
  cardHover: '#504945',
  cardHoverRgb: '80 73 69',
  
  /** Input */
  inputBg: '#32302f',
  inputBgRgb: '50 48 47',
  inputBorder: '#504945',
  inputBorderRgb: '80 73 69',
  inputFocus: '#83a598',
  inputFocusRgb: '131 165 152',
  inputPlaceholder: '#7c6f64',
  inputPlaceholderRgb: '124 111 100',
  
  /** Table */
  tableHeaderBg: '#3c3836',
  tableHeaderBgRgb: '60 56 54',
  tableRowHover: '#32302f',
  tableRowHoverRgb: '50 48 47',
  tableRowSelected: '#504945',
  tableRowSelectedRgb: '80 73 69',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#504945',
  badgeNeutralBgRgb: '80 73 69',
  badgeNeutralText: '#ebdbb2',
  badgeNeutralTextRgb: '235 219 178',

  // ============================================
  // Shadows & Overlays
  // ============================================
  shadowSm: '0 0 0',           // rgba(0, 0, 0, 0.05)
  shadowSmRgb: '0 0 0',
  shadowMd: '0 0 0',           // rgba(0, 0, 0, 0.1)
  shadowMdRgb: '0 0 0',
  shadowLg: '0 0 0',           // rgba(0, 0, 0, 0.15)
  shadowLgRgb: '0 0 0',
  overlayBg: '0 0 0',          // rgba(0, 0, 0, 0.5)
  overlayBgRgb: '0 0 0',
  backdrop: '0 0 0',           // rgba(0, 0, 0, 0.3)
  backdropRgb: '0 0 0',

  // ============================================
  // Semantic Extras
  // ============================================
  info: '#83a598',             // Gruvbox blue
  infoRgb: '131 165 152',
  infoSoft: '#3c3836',
  infoSoftRgb: '60 56 54',
  
  neutral: '#a89984',          // light2
  neutralRgb: '168 153 132',
  
  mutedPurple: '#d3869b',      // Gruvbox bright purple (for special highlights)
  mutedPurpleRgb: '211 134 155',
};
