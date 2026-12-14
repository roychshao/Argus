/**
 * Solarized Osaka Theme - Complete Color System
 * 
 * Based on the Solarized Osaka original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/craftzdog/solarized-osaka.nvim
 */

import type { ThemeConfig } from '../themes-new';

export const solarizedOsaka: ThemeConfig = {
  name: 'solarized-osaka',
  description: 'Solarized-inspired dark theme with deep teal backgrounds and warm accents',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#00141a',           // Bottom layer: base02 (deep teal)
  canvasRgb: '0 20 26',
  surface: '#00212b',          // Second layer: base01
  surfaceRgb: '0 33 43',
  surfaceMuted: '#002831',     // Third layer: base03 (darker)
  surfaceMutedRgb: '0 40 49',
  surfaceRaised: '#003642',    // Fourth layer: raised element
  surfaceRaisedRgb: '0 54 66',
  surfaceOverlay: '#004455',   // Fifth layer: top layer
  surfaceOverlayRgb: '0 68 85',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#ebcb8b',              // Primary text: base8 (yellow)
  inkRgb: '235 203 139',
  inkSoft: '#b58900',          // Secondary text: base9 (orange)
  inkSoftRgb: '181 137 0',
  inkMuted: '#657b83',         // Hint text: base00
  inkMutedRgb: '101 123 131',
  inkDisabled: '#586e75',      // Disabled text: base01
  inkDisabledRgb: '88 110 117',

  // ============================================
  // Borders
  // ============================================
  border: '#0d4b5e',           // General border: teal border
  borderRgb: '13 75 94',
  borderSubtle: '#00212b',     // Subtle divider: base01
  borderSubtleRgb: '0 33 43',
  borderStrong: '#2aa198',     // Strong border: cyan
  borderStrongRgb: '42 161 152',
  borderFocus: '#268bd2',      // Focus border: blue
  borderFocusRgb: '38 139 210',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#00141a',          // Sidebar background: base02
  sidebarRgb: '0 20 26',
  sidebarSurface: '#00212b',   // Sidebar inner area: base01
  sidebarSurfaceRgb: '0 33 43',
  sidebarText: '#ebcb8b',      // Sidebar text: base8
  sidebarTextRgb: '235 203 139',
  sidebarItemHover: '#002831', // Nav item hover: base03
  sidebarItemHoverRgb: '0 40 49',
  sidebarItemActive: '#268bd2', // Nav item active: blue
  sidebarItemActiveRgb: '38 139 210',

  // ============================================
  // Accent (brand color - Solarized uses  cyan/teal  as primary)
  // ============================================
  accent: '#2aa198',           // Primary color: cyan (Solarized cyan)
  accentRgb: '42 161 152',
  accentHover: '#23857d',      // hover: slightly darker cyan
  accentHoverRgb: '35 133 125',
  accentActive: '#1a6b64',     // active: darker
  accentActiveRgb: '26 107 100',
  accentSoft: '#002831',       // Soft background: base03
  accentSoftRgb: '0 40 49',
  accentSoftHover: '#003642',  // Soft background hover
  accentSoftHoverRgb: '0 54 66',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Solarized green */
  success: '#859900',
  successRgb: '133 153 0',
  successSoft: '#00212b',      // Use base01 as background
  successSoftRgb: '0 33 43',
  successBorder: '#6b7d00',    // darker green
  successBorderRgb: '107 125 0',
  
  /** Error: Solarized red */
  error: '#dc322f',
  errorRgb: '220 50 47',
  errorSoft: '#00212b',
  errorSoftRgb: '0 33 43',
  errorBorder: '#b32821',      // darker red
  errorBorderRgb: '179 40 33',
  
  /** Running: Solarized yellow */
  running: '#b58900',
  runningRgb: '181 137 0',
  runningSoft: '#00212b',
  runningSoftRgb: '0 33 43',
  runningBorder: '#947000',    // darker yellow
  runningBorderRgb: '148 112 0',
  
  /** Warning: Solarized orange */
  warning: '#cb4b16',
  warningRgb: '203 75 22',
  warningSoft: '#00212b',
  warningSoftRgb: '0 33 43',
  warningBorder: '#a63d12',    // darker orange
  warningBorderRgb: '166 61 18',
  
  /** Pending: use Solarized’s violet */
  pending: '#6c71c4',
  pendingRgb: '108 113 196',
  pendingSoft: '#00212b',
  pendingSoftRgb: '0 33 43',
  
  /** Queued: use a similar magenta */
  queued: '#d33682',
  queuedRgb: '211 54 130',
  queuedSoft: '#00212b',
  queuedSoftRgb: '0 33 43',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#2aa198',
  buttonPrimaryRgb: '42 161 152',
  buttonPrimaryHover: '#23857d',
  buttonPrimaryHoverRgb: '35 133 125',
  
  /** Secondary button: use surface */
  buttonSecondary: '#00212b',
  buttonSecondaryRgb: '0 33 43',
  buttonSecondaryHover: '#002831',
  buttonSecondaryHoverRgb: '0 40 49',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#00212b',
  buttonGhostHoverRgb: '0 33 43',
  
  /** Card */
  cardBg: '#00212b',
  cardBgRgb: '0 33 43',
  cardBorder: '#0d4b5e',
  cardBorderRgb: '13 75 94',
  cardHover: '#002831',
  cardHoverRgb: '0 40 49',
  
  /** Input */
  inputBg: '#00141a',
  inputBgRgb: '0 20 26',
  inputBorder: '#0d4b5e',
  inputBorderRgb: '13 75 94',
  inputFocus: '#268bd2',
  inputFocusRgb: '38 139 210',
  inputPlaceholder: '#586e75',
  inputPlaceholderRgb: '88 110 117',
  
  /** Table */
  tableHeaderBg: '#00212b',
  tableHeaderBgRgb: '0 33 43',
  tableRowHover: '#002831',
  tableRowHoverRgb: '0 40 49',
  tableRowSelected: '#003642',
  tableRowSelectedRgb: '0 54 66',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#0d4b5e',
  badgeNeutralBgRgb: '13 75 94',
  badgeNeutralText: '#ebcb8b',
  badgeNeutralTextRgb: '235 203 139',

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
  info: '#268bd2',             // Solarized blue
  infoRgb: '38 139 210',
  infoSoft: '#00212b',
  infoSoftRgb: '0 33 43',
  
  neutral: '#657b83',          // base00
  neutralRgb: '101 123 131',
  
  mutedPurple: '#6c71c4',      // Solarized violet
  mutedPurpleRgb: '108 113 196',
};
