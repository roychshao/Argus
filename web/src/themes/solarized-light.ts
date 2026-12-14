/**
 * Solarized Light Theme - Complete Color System
 * 
 * Based on the Solarized Light original color scheme, extended to a complete 134-field system
 * Reference: https://ethanschoonover.com/solarized/
 */

import type { ThemeConfig } from '../themes-new';

export const solarizedLight: ThemeConfig = {
  name: 'solarized-light',
  description: 'Solarized light theme with precise cyan and olive accents on a warm white background',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#fdf6e3',           // Bottom layer: base3 (white background/cream)
  canvasRgb: '253 246 227',
  surface: '#eee8d5',          // Second layer: base2
  surfaceRgb: '238 232 213',
  surfaceMuted: '#e8dfc4',     // Third layer: slightly darker
  surfaceMutedRgb: '232 223 196',
  surfaceRaised: '#d6cdb0',    // Fourth layer: base1 (raised element)
  surfaceRaisedRgb: '214 205 176',
  surfaceOverlay: '#93a1a1',   // Fifth layer: base01 (top layer)
  surfaceOverlayRgb: '147 161 161',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#657b83',              // Primary text: base00 (dark gray-blue)
  inkRgb: '101 123 131',
  inkSoft: '#586e75',          // Secondary text: base01
  inkSoftRgb: '88 110 117',
  inkMuted: '#839496',         // Hint text: base0
  inkMutedRgb: '131 148 150',
  inkDisabled: '#93a1a1',      // Disabled text: base01 (lighter)
  inkDisabledRgb: '147 161 161',

  // ============================================
  // Borders
  // ============================================
  border: '#93a1a1',           // General border: base01
  borderRgb: '147 161 161',
  borderSubtle: '#eee8d5',     // Subtle divider: base2
  borderSubtleRgb: '238 232 213',
  borderStrong: '#839496',     // Strong border: base0
  borderStrongRgb: '131 148 150',
  borderFocus: '#268bd2',      // Focus border: blue
  borderFocusRgb: '38 139 210',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#eee8d5',          // Sidebar background: base2
  sidebarRgb: '238 232 213',
  sidebarSurface: '#e8dfc4',   // Sidebar inner area: slightly darker
  sidebarSurfaceRgb: '232 223 196',
  sidebarText: '#657b83',      // Sidebar text: base00
  sidebarTextRgb: '101 123 131',
  sidebarItemHover: '#d6cdb0', // Nav item hover: base1
  sidebarItemHoverRgb: '214 205 176',
  sidebarItemActive: '#268bd2', // Nav item active: blue
  sidebarItemActiveRgb: '38 139 210',

  // ============================================
  // Accent (brand color - Solarized Light uses  blue  as primary)
  // ============================================
  accent: '#268bd2',           // Primary color: blue
  accentRgb: '38 139 210',
  accentHover: '#2076b8',      // hover: deeper blue
  accentHoverRgb: '32 118 184',
  accentActive: '#1a619e',     // active: deepest
  accentActiveRgb: '26 97 158',
  accentSoft: '#eee8d5',       // Soft background: base2
  accentSoftRgb: '238 232 213',
  accentSoftHover: '#e8dfc4',  // Soft background hover
  accentSoftHoverRgb: '232 223 196',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Solarized Light green */
  success: '#859900',
  successRgb: '133 153 0',
  successSoft: '#eee8d5',      // Use base2 as background
  successSoftRgb: '238 232 213',
  successBorder: '#6b7d00',    // darker green
  successBorderRgb: '107 125 0',
  
  /** Error: Solarized Light red */
  error: '#dc322f',
  errorRgb: '220 50 47',
  errorSoft: '#eee8d5',
  errorSoftRgb: '238 232 213',
  errorBorder: '#b32821',      // darker red
  errorBorderRgb: '179 40 33',
  
  /** Running: Solarized Light yellow */
  running: '#b58900',
  runningRgb: '181 137 0',
  runningSoft: '#eee8d5',
  runningSoftRgb: '238 232 213',
  runningBorder: '#947000',    // darker yellow
  runningBorderRgb: '148 112 0',
  
  /** Warning: Solarized Light orange */
  warning: '#cb4b16',
  warningRgb: '203 75 22',
  warningSoft: '#eee8d5',
  warningSoftRgb: '238 232 213',
  warningBorder: '#a63d12',    // darker orange
  warningBorderRgb: '166 61 18',
  
  /** Pending: use Solarized’s violet */
  pending: '#6c71c4',
  pendingRgb: '108 113 196',
  pendingSoft: '#eee8d5',
  pendingSoftRgb: '238 232 213',
  
  /** Queued: use a similar magenta */
  queued: '#d33682',
  queuedRgb: '211 54 130',
  queuedSoft: '#eee8d5',
  queuedSoftRgb: '238 232 213',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#268bd2',
  buttonPrimaryRgb: '38 139 210',
  buttonPrimaryHover: '#2076b8',
  buttonPrimaryHoverRgb: '32 118 184',
  
  /** Secondary button: use surface */
  buttonSecondary: '#eee8d5',
  buttonSecondaryRgb: '238 232 213',
  buttonSecondaryHover: '#e8dfc4',
  buttonSecondaryHoverRgb: '232 223 196',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#eee8d5',
  buttonGhostHoverRgb: '238 232 213',
  
  /** Card */
  cardBg: '#eee8d5',
  cardBgRgb: '238 232 213',
  cardBorder: '#93a1a1',
  cardBorderRgb: '147 161 161',
  cardHover: '#e8dfc4',
  cardHoverRgb: '232 223 196',
  
  /** Input */
  inputBg: '#fdf6e3',
  inputBgRgb: '253 246 227',
  inputBorder: '#93a1a1',
  inputBorderRgb: '147 161 161',
  inputFocus: '#268bd2',
  inputFocusRgb: '38 139 210',
  inputPlaceholder: '#839496',
  inputPlaceholderRgb: '131 148 150',
  
  /** Table */
  tableHeaderBg: '#eee8d5',
  tableHeaderBgRgb: '238 232 213',
  tableRowHover: '#e8dfc4',
  tableRowHoverRgb: '232 223 196',
  tableRowSelected: '#d6cdb0',
  tableRowSelectedRgb: '214 205 176',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#93a1a1',
  badgeNeutralBgRgb: '147 161 161',
  badgeNeutralText: '#fdf6e3',
  badgeNeutralTextRgb: '253 246 227',

  // ============================================
  // Shadows & Overlays
  // ============================================
  shadowSm: '0 0 0',
  shadowSmRgb: '0 0 0',
  shadowMd: '0 0 0',
  shadowMdRgb: '0 0 0',
  shadowLg: '0 0 0',
  shadowLgRgb: '0 0 0',
  overlayBg: '0 0 0',
  overlayBgRgb: '0 0 0',
  backdrop: '0 0 0',
  backdropRgb: '0 0 0',

  // ============================================
  // Semantic Extras
  // ============================================
  info: '#2aa198',             // Solarized cyan
  infoRgb: '42 161 152',
  infoSoft: '#eee8d5',
  infoSoftRgb: '238 232 213',
  
  neutral: '#839496',          // base0
  neutralRgb: '131 148 150',
  
  mutedPurple: '#6c71c4',      // Solarized violet
  mutedPurpleRgb: '108 113 196',
};
