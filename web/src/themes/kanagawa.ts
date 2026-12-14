/**
 * Kanagawa Theme - Complete Color System
 * 
 * Based on the Kanagawa Wave original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/rebelot/kanagawa.nvim
 */

import type { ThemeConfig } from '../themes-new';

export const kanagawa: ThemeConfig = {
  name: 'kanagawa',
  description: 'Dark theme inspired by the Great Wave off Kanagawa, with deep blue backgrounds and warm accents',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#1f1f28',           // Bottom layer: sumiInk-0 ( darkest)
  canvasRgb: '31 31 40',
  surface: '#2a2a37',          // Second layer: sumiInk-1
  surfaceRgb: '42 42 55',
  surfaceMuted: '#22222e',     // Third layer: sumiInk0 ( darker)
  surfaceMutedRgb: '34 34 46',
  surfaceRaised: '#363646',    // Fourth layer: sumiInk-2 (raised element)
  surfaceRaisedRgb: '54 54 70',
  surfaceOverlay: '#434369',   // Fifth layer: waveBlue-1 (top layer)
  surfaceOverlayRgb: '67 67 105',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#dcd7ba',              // Primary text: fujiWhite
  inkRgb: '220 215 186',
  inkSoft: '#c8c093',          // Secondary text: oldWhite
  inkSoftRgb: '200 192 147',
  inkMuted: '#727169',         // Hint text: fujiGray
  inkMutedRgb: '114 113 105',
  inkDisabled: '#54546d',      // Disabled text: sumiInk-4
  inkDisabledRgb: '84 84 109',

  // ============================================
  // Borders
  // ============================================
  border: '#54546d',           // General border: sumiInk-4
  borderRgb: '84 84 109',
  borderSubtle: '#2a2a37',     // Subtle divider: sumiInk-1
  borderSubtleRgb: '42 42 55',
  borderStrong: '#6267a3',     // Strong border: waveBlue-2
  borderStrongRgb: '98 103 163',
  borderFocus: '#7e9cd8',      // Focus border: crystalBlue
  borderFocusRgb: '126 156 216',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#16161d',          // Sidebar background: sumiInk0 ( darkest)
  sidebarRgb: '22 22 29',
  sidebarSurface: '#2a2a37',   // Sidebar inner area: sumiInk-1
  sidebarSurfaceRgb: '42 42 55',
  sidebarText: '#dcd7ba',      // Sidebar text: fujiWhite
  sidebarTextRgb: '220 215 186',
  sidebarItemHover: '#363646', // Nav item hover: sumiInk-2
  sidebarItemHoverRgb: '54 54 70',
  sidebarItemActive: '#7e9cd8', // Nav item active: crystalBlue
  sidebarItemActiveRgb: '126 156 216',

  // ============================================
  // Accent (brand color - Kanagawa uses blue as primary)
  // ============================================
  accent: '#7e9cd8',           // Primary color: crystalBlue
  accentRgb: '126 156 216',
  accentHover: '#6b8bc4',      // hover: slightly darker blue
  accentHoverRgb: '107 139 196',
  accentActive: '#5878b0',     // active: darker
  accentActiveRgb: '88 120 176',
  accentSoft: '#363646',       // Soft background: sumiInk-2
  accentSoftRgb: '54 54 70',
  accentSoftHover: '#434369',  // Soft background hover: waveBlue-1
  accentSoftHoverRgb: '67 67 105',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Kanagawa green (autumnGreen) */
  success: '#98bb6c',
  successRgb: '152 187 108',
  successSoft: '#2a2a37',      // Use sumiInk-1 as background
  successSoftRgb: '42 42 55',
  successBorder: '#87a556',    // darker green (border)
  successBorderRgb: '135 165 86',
  
  /** Error: Kanagawa red (autumnRed) */
  error: '#c34043',
  errorRgb: '195 64 67',
  errorSoft: '#2a2a37',
  errorSoftRgb: '42 42 55',
  errorBorder: '#e82424',      // samuraiRed (brighter)
  errorBorderRgb: '232 36 36',
  
  /** Running: Kanagawa yellow (carpYellow) */
  running: '#e6c384',
  runningRgb: '230 195 132',
  runningSoft: '#2a2a37',
  runningSoftRgb: '42 42 55',
  runningBorder: '#dca561',    // darker yellow
  runningBorderRgb: '220 165 97',
  
  /** Warning: Kanagawa orange (roninYellow) */
  warning: '#ffa066',
  warningRgb: '255 160 102',
  warningSoft: '#2a2a37',
  warningSoftRgb: '42 42 55',
  warningBorder: '#ff9e3b',    // brighter orange
  warningBorderRgb: '255 158 59',
  
  /** Pending: use Kanagawa’s violet */
  pending: '#938aa9',
  pendingRgb: '147 138 169',
  pendingSoft: '#2a2a37',
  pendingSoftRgb: '42 42 55',
  
  /** Queued: use a similar blue */
  queued: '#7fb4ca',
  queuedRgb: '127 180 202',
  queuedSoft: '#2a2a37',
  queuedSoftRgb: '42 42 55',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#7e9cd8',
  buttonPrimaryRgb: '126 156 216',
  buttonPrimaryHover: '#6b8bc4',
  buttonPrimaryHoverRgb: '107 139 196',
  
  /** Secondary button: use surface */
  buttonSecondary: '#2a2a37',
  buttonSecondaryRgb: '42 42 55',
  buttonSecondaryHover: '#363646',
  buttonSecondaryHoverRgb: '54 54 70',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#2a2a37',
  buttonGhostHoverRgb: '42 42 55',
  
  /** Card */
  cardBg: '#2a2a37',
  cardBgRgb: '42 42 55',
  cardBorder: '#54546d',
  cardBorderRgb: '84 84 109',
  cardHover: '#363646',
  cardHoverRgb: '54 54 70',
  
  /** Input */
  inputBg: '#22222e',
  inputBgRgb: '34 34 46',
  inputBorder: '#54546d',
  inputBorderRgb: '84 84 109',
  inputFocus: '#7e9cd8',
  inputFocusRgb: '126 156 216',
  inputPlaceholder: '#727169',
  inputPlaceholderRgb: '114 113 105',
  
  /** Table */
  tableHeaderBg: '#2a2a37',
  tableHeaderBgRgb: '42 42 55',
  tableRowHover: '#363646',
  tableRowHoverRgb: '54 54 70',
  tableRowSelected: '#434369',
  tableRowSelectedRgb: '67 67 105',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#54546d',
  badgeNeutralBgRgb: '84 84 109',
  badgeNeutralText: '#dcd7ba',
  badgeNeutralTextRgb: '220 215 186',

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
  info: '#7fb4ca',             // Kanagawa springBlue
  infoRgb: '127 180 202',
  infoSoft: '#2a2a37',
  infoSoftRgb: '42 42 55',
  
  neutral: '#727169',          // fujiGray
  neutralRgb: '114 113 105',
  
  mutedPurple: '#957fb8',      // Kanagawa oniViolet
  mutedPurpleRgb: '149 127 184',
};
