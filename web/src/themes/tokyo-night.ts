/**
 * Tokyo Night Theme - Complete Color System
 * 
 * Based on the Tokyo Night original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/folke/tokyo.nvim
 */

import type { ThemeConfig } from '../themes-new';

export const tokyoNight: ThemeConfig = {
  name: 'tokyo-night',
  description: 'Deep blue-black backgrounds with vibrant neon accents, inspired by Tokyo city lights',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#1a1b26',           // Bottom layer: dark
  canvasRgb: '26 27 38',
  surface: '#24283b',          // Second layer: dark2 (surface)
  surfaceRgb: '36 40 59',
  surfaceMuted: '#1f2335',     // Third layer: slightly darker surface
  surfaceMutedRgb: '31 35 53',
  surfaceRaised: '#292e42',    // Fourth layer: raised element (cursorline)
  surfaceRaisedRgb: '41 46 66',
  surfaceOverlay: '#343a52',   // Fifth layer: top-layer overlay
  surfaceOverlayRgb: '52 58 82',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#c0caf5',              // Primary text: foreground
  inkRgb: '192 202 245',
  inkSoft: '#a9b1d6',          // Secondary text: fg_dark
  inkSoftRgb: '169 177 214',
  inkMuted: '#565f89',         // Hint text: comment
  inkMutedRgb: '86 95 137',
  inkDisabled: '#414868',      // Disabled text: terminal_black
  inkDisabledRgb: '65 72 104',

  // ============================================
  // Borders
  // ============================================
  border: '#414868',           // General border: terminal_black
  borderRgb: '65 72 104',
  borderSubtle: '#24283b',     // Subtle divider: dark2
  borderSubtleRgb: '36 40 59',
  borderStrong: '#545c7e',     // Strong border: visual
  borderStrongRgb: '84 92 126',
  borderFocus: '#7aa2f7',      // Focus border: blue (neon)
  borderFocusRgb: '122 162 247',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#16161e',          // Sidebar background: darker
  sidebarRgb: '22 22 30',
  sidebarSurface: '#24283b',   // Sidebar inner area: dark2
  sidebarSurfaceRgb: '36 40 59',
  sidebarText: '#c0caf5',      // Sidebar text: foreground
  sidebarTextRgb: '192 202 245',
  sidebarItemHover: '#292e42', // Nav item hover: cursorline
  sidebarItemHoverRgb: '41 46 66',
  sidebarItemActive: '#7aa2f7', // Nav item active: blue
  sidebarItemActiveRgb: '122 162 247',

  // ============================================
  // Accent (brand color - Tokyo Night uses blue as primary)
  // ============================================
  accent: '#7aa2f7',           // Primary color: blue (neon)
  accentRgb: '122 162 247',
  accentHover: '#5d8cdf',      // hover: slightly darker blue
  accentHoverRgb: '93 140 223',
  accentActive: '#4a7bcf',     // active: darker
  accentActiveRgb: '74 123 207',
  accentSoft: '#292e42',       // Soft background: cursorline
  accentSoftRgb: '41 46 66',
  accentSoftHover: '#343a52',  // Soft background hover: overlay
  accentSoftHoverRgb: '52 58 82',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Tokyo Night bright_green */
  success: '#9ece6a',
  successRgb: '158 206 106',
  successSoft: '#24283b',      // Use dark2 as background
  successSoftRgb: '36 40 59',
  successBorder: '#73daca',    // cyan-green (border)
  successBorderRgb: '115 218 170',
  
  /** Error: Tokyo Night bright_red */
  error: '#f7768e',
  errorRgb: '247 118 142',
  errorSoft: '#24283b',
  errorSoftRgb: '36 40 59',
  errorBorder: '#db4b4b',      // red (border)
  errorBorderRgb: '219 75 75',
  
  /** Running: Tokyo Night yellow */
  running: '#e0af68',
  runningRgb: '224 175 104',
  runningSoft: '#24283b',
  runningSoftRgb: '36 40 59',
  runningBorder: '#c79658',    // darker yellow
  runningBorderRgb: '199 150 88',
  
  /** Warning: Tokyo Night orange */
  warning: '#ff9e64',
  warningRgb: '255 158 100',
  warningSoft: '#24283b',
  warningSoftRgb: '36 40 59',
  warningBorder: '#e68a5a',    // darker orange
  warningBorderRgb: '230 138 90',
  
  /** Pending: use Tokyo Night’s gray */
  pending: '#565f89',
  pendingRgb: '86 95 137',
  pendingSoft: '#24283b',
  pendingSoftRgb: '36 40 59',
  
  /** Queued: use a similar gray */
  queued: '#414868',
  queuedRgb: '65 72 104',
  queuedSoft: '#24283b',
  queuedSoftRgb: '36 40 59',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#7aa2f7',
  buttonPrimaryRgb: '122 162 247',
  buttonPrimaryHover: '#5d8cdf',
  buttonPrimaryHoverRgb: '93 140 223',
  
  /** Secondary button: use surface */
  buttonSecondary: '#24283b',
  buttonSecondaryRgb: '36 40 59',
  buttonSecondaryHover: '#292e42',
  buttonSecondaryHoverRgb: '41 46 66',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#24283b',
  buttonGhostHoverRgb: '36 40 59',
  
  /** Card */
  cardBg: '#24283b',
  cardBgRgb: '36 40 59',
  cardBorder: '#414868',
  cardBorderRgb: '65 72 104',
  cardHover: '#292e42',
  cardHoverRgb: '41 46 66',
  
  /** Input */
  inputBg: '#1f2335',
  inputBgRgb: '31 35 53',
  inputBorder: '#414868',
  inputBorderRgb: '65 72 104',
  inputFocus: '#7aa2f7',
  inputFocusRgb: '122 162 247',
  inputPlaceholder: '#565f89',
  inputPlaceholderRgb: '86 95 137',
  
  /** Table */
  tableHeaderBg: '#24283b',
  tableHeaderBgRgb: '36 40 59',
  tableRowHover: '#1f2335',
  tableRowHoverRgb: '31 35 53',
  tableRowSelected: '#292e42',
  tableRowSelectedRgb: '41 46 66',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#414868',
  badgeNeutralBgRgb: '65 72 104',
  badgeNeutralText: '#c0caf5',
  badgeNeutralTextRgb: '192 202 245',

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
  info: '#7dcfff',             // Tokyo Night cyan
  infoRgb: '125 207 255',
  infoSoft: '#24283b',
  infoSoftRgb: '36 40 59',
  
  neutral: '#565f89',          // comment gray
  neutralRgb: '86 95 137',
  
  mutedPurple: '#bb9af7',      // Tokyo Night bright purple
  mutedPurpleRgb: '187 154 247',
};
