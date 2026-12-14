/**
 * Everforest Theme - Complete Color System
 * 
 * Based on the Everforest original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/sainnhe/everforest
 */

import type { ThemeConfig } from '../themes-new';

export const everforest: ThemeConfig = {
  name: 'everforest',
  description: 'Green-ish dark theme with soft, contrasting colors designed to reduce contrast and make it easier to focus',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#2d353b',           // Bottom layer: bg0 (main background)
  canvasRgb: '45 53 59',
  surface: '#343f44',          // Second layer: bg1 (lighter background)
  surfaceRgb: '52 63 68',
  surfaceMuted: '#3a454a',     // Third layer: bg2 (even lighter)
  surfaceMutedRgb: '58 69 74',
  surfaceRaised: '#445055',    // Fourth layer: bg3 (raised element)
  surfaceRaisedRgb: '68 80 85',
  surfaceOverlay: '#4f5b58',   // Fifth layer: bg5 (top layer)
  surfaceOverlayRgb: '79 91 88',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#d3c6aa',              // Primary text: fg
  inkRgb: '211 198 170',
  inkSoft: '#c5b89d',          // Secondary text: slightly darker fg
  inkSoftRgb: '197 184 157',
  inkMuted: '#859289',         // Hint text: grey1
  inkMutedRgb: '133 146 137',
  inkDisabled: '#7a8478',      // Disabled text: grey0
  inkDisabledRgb: '122 132 120',

  // ============================================
  // Borders
  // ============================================
  border: '#4f585e',           // General border: bg5
  borderRgb: '79 88 94',
  borderSubtle: '#343f44',     // Subtle divider: bg1
  borderSubtleRgb: '52 63 68',
  borderStrong: '#596763',     // Strong border: bg5 variant
  borderStrongRgb: '89 103 99',
  borderFocus: '#a7c080',      // Focus border: green
  borderFocusRgb: '167 192 128',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#2b3339',          // Sidebar background: bg_dim
  sidebarRgb: '43 51 57',
  sidebarSurface: '#343f44',   // Sidebar inner area: bg1
  sidebarSurfaceRgb: '52 63 68',
  sidebarText: '#d3c6aa',      // Sidebar text: fg
  sidebarTextRgb: '211 198 170',
  sidebarItemHover: '#3a454a', // Nav item hover: bg2
  sidebarItemHoverRgb: '58 69 74',
  sidebarItemActive: '#445055', // Nav item active: bg3
  sidebarItemActiveRgb: '68 80 85',

  // ============================================
  // Accent (brand color - Everforest uses green as primary)
  // ============================================
  accent: '#a7c080',           // Primary color: green
  accentRgb: '167 192 128',
  accentHover: '#8da16b',      // hover: slightly darker green
  accentHoverRgb: '141 161 107',
  accentActive: '#788a5a',     // active: darker
  accentActiveRgb: '120 138 90',
  accentSoft: '#3a454a',       // Soft background: bg2
  accentSoftRgb: '58 69 74',
  accentSoftHover: '#445055',  // Soft background hover: bg3
  accentSoftHoverRgb: '68 80 85',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Everforest green (same as accent) */
  success: '#a7c080',
  successRgb: '167 192 128',
  successSoft: '#343f44',      // Use bg1 as background
  successSoftRgb: '52 63 68',
  successBorder: '#83c092',    // aqua (border)
  successBorderRgb: '131 192 146',
  
  /** Error: Everforest red */
  error: '#e67e80',
  errorRgb: '230 126 128',
  errorSoft: '#343f44',
  errorSoftRgb: '52 63 68',
  errorBorder: '#f85552',      // bright red
  errorBorderRgb: '248 85 82',
  
  /** Running: Everforest yellow */
  running: '#dbbc7f',
  runningRgb: '219 188 127',
  runningSoft: '#343f44',
  runningSoftRgb: '52 63 68',
  runningBorder: '#ea9871',    // orange
  runningBorderRgb: '234 152 113',
  
  /** Warning: Everforest orange */
  warning: '#e69875',
  warningRgb: '230 152 117',
  warningSoft: '#343f44',
  warningSoftRgb: '52 63 68',
  warningBorder: '#dbbc7f',    // yellow (border)
  warningBorderRgb: '219 188 127',
  
  /** Pending: use Everforest’s purple */
  pending: '#d699b6',
  pendingRgb: '214 153 182',
  pendingSoft: '#343f44',
  pendingSoftRgb: '52 63 68',
  
  /** Queued: use a similar aqua */
  queued: '#7fbbb3',
  queuedRgb: '127 187 179',
  queuedSoft: '#343f44',
  queuedSoftRgb: '52 63 68',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#a7c080',
  buttonPrimaryRgb: '167 192 128',
  buttonPrimaryHover: '#8da16b',
  buttonPrimaryHoverRgb: '141 161 107',
  
  /** Secondary button: use surface */
  buttonSecondary: '#343f44',
  buttonSecondaryRgb: '52 63 68',
  buttonSecondaryHover: '#3a454a',
  buttonSecondaryHoverRgb: '58 69 74',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#343f44',
  buttonGhostHoverRgb: '52 63 68',
  
  /** Card */
  cardBg: '#343f44',
  cardBgRgb: '52 63 68',
  cardBorder: '#4f585e',
  cardBorderRgb: '79 88 94',
  cardHover: '#3a454a',
  cardHoverRgb: '58 69 74',
  
  /** Input */
  inputBg: '#2d353b',
  inputBgRgb: '45 53 59',
  inputBorder: '#4f585e',
  inputBorderRgb: '79 88 94',
  inputFocus: '#a7c080',
  inputFocusRgb: '167 192 128',
  inputPlaceholder: '#859289',
  inputPlaceholderRgb: '133 146 137',
  
  /** Table */
  tableHeaderBg: '#343f44',
  tableHeaderBgRgb: '52 63 68',
  tableRowHover: '#3a454a',
  tableRowHoverRgb: '58 69 74',
  tableRowSelected: '#445055',
  tableRowSelectedRgb: '68 80 85',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#4f585e',
  badgeNeutralBgRgb: '79 88 94',
  badgeNeutralText: '#d3c6aa',
  badgeNeutralTextRgb: '211 198 170',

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
  info: '#7fbbb3',             // Everforest aqua
  infoRgb: '127 187 179',
  infoSoft: '#343f44',
  infoSoftRgb: '52 63 68',
  
  neutral: '#859289',          // grey1
  neutralRgb: '133 146 137',
  
  mutedPurple: '#d699b6',      // Everforest purple
  mutedPurpleRgb: '214 153 182',
};
