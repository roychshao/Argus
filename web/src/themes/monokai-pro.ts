/**
 * Monokai Pro Theme - Complete Color System
 * 
 * Based on the Monokai Pro original color scheme, extended to a complete 134-field system
 * Reference: https://monokai.pro/
 */

import type { ThemeConfig } from '../themes-new';

export const monokaiPro: ThemeConfig = {
  name: 'monokai-pro',
  description: 'Modern Monokai with refined contrast and vibrant syntax colors',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#2d2a2e',           // Bottom layer: background
  canvasRgb: '45 42 46',
  surface: '#403e41',          // Second layer: background-alt
  surfaceRgb: '64 62 65',
  surfaceMuted: '#363437',     // Third layer: slightly darker
  surfaceMutedRgb: '54 52 55',
  surfaceRaised: '#525055',    // Fourth layer: raised element
  surfaceRaisedRgb: '82 80 85',
  surfaceOverlay: '#646267',   // Fifth layer: top layer
  surfaceOverlayRgb: '100 98 103',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#fcfcfa',              // Primary text: foreground
  inkRgb: '252 252 250',
  inkSoft: '#e8e8e5',          // Secondary text: slightly darker fg
  inkSoftRgb: '232 232 229',
  inkMuted: '#939293',         // Hint text: comment
  inkMutedRgb: '147 146 147',
  inkDisabled: '#727072',      // Disabled text: comment-dark
  inkDisabledRgb: '114 112 114',

  // ============================================
  // Borders
  // ============================================
  border: '#575b60',           // General border
  borderRgb: '87 91 96',
  borderSubtle: '#403e41',     // Subtle divider: background-alt
  borderSubtleRgb: '64 62 65',
  borderStrong: '#6e6d70',     // Strong border
  borderStrongRgb: '110 109 112',
  borderFocus: '#ffd866',      // Focus border: yellow
  borderFocusRgb: '255 216 102',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#221f22',          // Sidebar background:  darker
  sidebarRgb: '34 31 34',
  sidebarSurface: '#403e41',   // Sidebar inner area: background-alt
  sidebarSurfaceRgb: '64 62 65',
  sidebarText: '#fcfcfa',      // Sidebar text: foreground
  sidebarTextRgb: '252 252 250',
  sidebarItemHover: '#525055', // Nav item hover
  sidebarItemHoverRgb: '82 80 85',
  sidebarItemActive: '#ffd866', // Nav item active: yellow
  sidebarItemActiveRgb: '255 216 102',

  // ============================================
  // Accent (brand color - Monokai uses yellow as primary)
  // ============================================
  accent: '#ffd866',           // Primary color: yellow
  accentRgb: '255 216 102',
  accentHover: '#ebc65a',      // hover: slightly darker yellow
  accentHoverRgb: '235 198 90',
  accentActive: '#d4b44e',     // active: darker
  accentActiveRgb: '212 180 78',
  accentSoft: '#525055',       // Soft background
  accentSoftRgb: '82 80 85',
  accentSoftHover: '#646267',  // Soft background hover
  accentSoftHoverRgb: '100 98 103',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Monokai green */
  success: '#a9dc76',
  successRgb: '169 220 118',
  successSoft: '#403e41',      // Use background-alt as background
  successSoftRgb: '64 62 65',
  successBorder: '#87b55e',    // darker green
  successBorderRgb: '135 181 94',
  
  /** Error: Monokai pink/red */
  error: '#ff6188',
  errorRgb: '255 97 136',
  errorSoft: '#403e41',
  errorSoftRgb: '64 62 65',
  errorBorder: '#e0456b',      // darker pink
  errorBorderRgb: '224 69 107',
  
  /** Running: Monokai orange */
  running: '#fc9867',
  runningRgb: '252 152 103',
  runningSoft: '#403e41',
  runningSoftRgb: '64 62 65',
  runningBorder: '#e07d4f',    // darker orange
  runningBorderRgb: '224 125 79',
  
  /** Warning: Monokai yellow (same as accent) */
  warning: '#ffd866',
  warningRgb: '255 216 102',
  warningSoft: '#403e41',
  warningSoftRgb: '64 62 65',
  warningBorder: '#ebc65a',    // darker yellow
  warningBorderRgb: '235 198 90',
  
  /** Pending: use Monokai’s purple */
  pending: '#ab9df2',
  pendingRgb: '171 157 242',
  pendingSoft: '#403e41',
  pendingSoftRgb: '64 62 65',
  
  /** Queued: use a similar cyan */
  queued: '#78dce8',
  queuedRgb: '120 220 232',
  queuedSoft: '#403e41',
  queuedSoftRgb: '64 62 65',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#ffd866',
  buttonPrimaryRgb: '255 216 102',
  buttonPrimaryHover: '#ebc65a',
  buttonPrimaryHoverRgb: '235 198 90',
  
  /** Secondary button: use surface */
  buttonSecondary: '#403e41',
  buttonSecondaryRgb: '64 62 65',
  buttonSecondaryHover: '#525055',
  buttonSecondaryHoverRgb: '82 80 85',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#403e41',
  buttonGhostHoverRgb: '64 62 65',
  
  /** Card */
  cardBg: '#403e41',
  cardBgRgb: '64 62 65',
  cardBorder: '#575b60',
  cardBorderRgb: '87 91 96',
  cardHover: '#525055',
  cardHoverRgb: '82 80 85',
  
  /** Input */
  inputBg: '#2d2a2e',
  inputBgRgb: '45 42 46',
  inputBorder: '#575b60',
  inputBorderRgb: '87 91 96',
  inputFocus: '#ffd866',
  inputFocusRgb: '255 216 102',
  inputPlaceholder: '#939293',
  inputPlaceholderRgb: '147 146 147',
  
  /** Table */
  tableHeaderBg: '#403e41',
  tableHeaderBgRgb: '64 62 65',
  tableRowHover: '#525055',
  tableRowHoverRgb: '82 80 85',
  tableRowSelected: '#646267',
  tableRowSelectedRgb: '100 98 103',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#575b60',
  badgeNeutralBgRgb: '87 91 96',
  badgeNeutralText: '#fcfcfa',
  badgeNeutralTextRgb: '252 252 250',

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
  info: '#78dce8',             // Monokai cyan
  infoRgb: '120 220 232',
  infoSoft: '#403e41',
  infoSoftRgb: '64 62 65',
  
  neutral: '#939293',          // comment
  neutralRgb: '147 146 147',
  
  mutedPurple: '#ab9df2',      // Monokai purple
  mutedPurpleRgb: '171 157 242',
};
