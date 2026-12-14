/**
 * Gruvbox Light Theme - Complete Color System
 * 
 * Based on the Gruvbox Light original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/morhetz/gruvbox
 */

import type { ThemeConfig } from '../themes-new';

export const gruvboxLight: ThemeConfig = {
  name: 'gruvbox-light',
  description: 'Gruvbox light with cream background, warm and comfortable colors',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#f9f5d7',           // Bottom layer: light0 (cream/white background)
  canvasRgb: '249 245 215',
  surface: '#fbf1c7',          // Second layer: light1
  surfaceRgb: '251 241 199',
  surfaceMuted: '#f2e5bc',     // Third layer: light2
  surfaceMutedRgb: '242 229 188',
  surfaceRaised: '#ebdbb2',    // Fourth layer: light3 (raised element)
  surfaceRaisedRgb: '235 219 178',
  surfaceOverlay: '#d5c4a1',   // Fifth layer: light4 (top layer)
  surfaceOverlayRgb: '213 196 161',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#282828',              // Primary text: dark0 (dark gray/black)
  inkRgb: '40 40 40',
  inkSoft: '#3c3836',          // Secondary text: dark1
  inkSoftRgb: '60 56 54',
  inkMuted: '#7c6f64',         // Hint text: dark4
  inkMutedRgb: '124 111 100',
  inkDisabled: '#a89984',      // Disabled text: dark3 (lighter)
  inkDisabledRgb: '168 153 132',

  // ============================================
  // Borders
  // ============================================
  border: '#d5c4a1',           // General border: light4
  borderRgb: '213 196 161',
  borderSubtle: '#ebdbb2',     // Subtle divider: light3
  borderSubtleRgb: '235 219 178',
  borderStrong: '#a89984',     // Strong border: dark3
  borderStrongRgb: '168 153 132',
  borderFocus: '#458588',      // Focus border: blue (neutral)
  borderFocusRgb: '69 133 136',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#ebdbb2',          // Sidebar background: light3 (beige)
  sidebarRgb: '235 219 178',
  sidebarSurface: '#f2e5bc',   // Sidebar inner area: light2
  sidebarSurfaceRgb: '242 229 188',
  sidebarText: '#282828',      // Sidebar text: dark0
  sidebarTextRgb: '40 40 40',
  sidebarItemHover: '#d5c4a1', // Nav item hover: light4
  sidebarItemHoverRgb: '213 196 161',
  sidebarItemActive: '#b8bb26', // Nav item active: green (neutral)
  sidebarItemActiveRgb: '184 187 38',

  // ============================================
  // Accent (brand color - Gruvbox Light uses green as primary)
  // ============================================
  accent: '#689d6a',           // Primary color: neutral_green (comfortable tea-brown)
  accentRgb: '104 157 106',
  accentHover: '#557e55',      // hover: deeper green
  accentHoverRgb: '85 126 85',
  accentActive: '#456345',     // active: deepest
  accentActiveRgb: '69 99 69',
  accentSoft: '#f2e5bc',       // Soft background: light2
  accentSoftRgb: '242 229 188',
  accentSoftHover: '#ebdbb2',  // Soft background hover: light3
  accentSoftHoverRgb: '235 219 178',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Gruvbox Light green */
  success: '#98971a',
  successRgb: '152 151 26',
  successSoft: '#fbf1c7',      // Use light1 as background
  successSoftRgb: '251 241 199',
  successBorder: '#689d6a',    // neutral_green
  successBorderRgb: '104 157 106',
  
  /** Error: Gruvbox Light red */
  error: '#cc241d',
  errorRgb: '204 36 29',
  errorSoft: '#fbf1c7',
  errorSoftRgb: '251 241 199',
  errorBorder: '#9d0006',      // neutral_red (dark)
  errorBorderRgb: '157 0 6',
  
  /** Running: Gruvbox Light blue */
  running: '#458588',
  runningRgb: '69 133 136',
  runningSoft: '#fbf1c7',
  runningSoftRgb: '251 241 199',
  runningBorder: '#076678',    // neutral_blue (dark)
  runningBorderRgb: '7 102 120',
  
  /** Warning: Gruvbox Light yellow/orange */
  warning: '#d79921',
  warningRgb: '215 153 33',
  warningSoft: '#fbf1c7',
  warningSoftRgb: '251 241 199',
  warningBorder: '#b57614',    // neutral_yellow (dark)
  warningBorderRgb: '181 118 20',
  
  /** Pending: use Gruvbox’s purple */
  pending: '#b16286',
  pendingRgb: '177 98 134',
  pendingSoft: '#fbf1c7',
  pendingSoftRgb: '251 241 199',
  
  /** Queued: use a similar aqua */
  queued: '#689d6a',
  queuedRgb: '104 157 106',
  queuedSoft: '#fbf1c7',
  queuedSoftRgb: '251 241 199',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#689d6a',
  buttonPrimaryRgb: '104 157 106',
  buttonPrimaryHover: '#557e55',
  buttonPrimaryHoverRgb: '85 126 85',
  
  /** Secondary button: use surface */
  buttonSecondary: '#fbf1c7',
  buttonSecondaryRgb: '251 241 199',
  buttonSecondaryHover: '#f2e5bc',
  buttonSecondaryHoverRgb: '242 229 188',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#fbf1c7',
  buttonGhostHoverRgb: '251 241 199',
  
  /** Card */
  cardBg: '#fbf1c7',
  cardBgRgb: '251 241 199',
  cardBorder: '#d5c4a1',
  cardBorderRgb: '213 196 161',
  cardHover: '#f2e5bc',
  cardHoverRgb: '242 229 188',
  
  /** Input */
  inputBg: '#f9f5d7',
  inputBgRgb: '249 245 215',
  inputBorder: '#d5c4a1',
  inputBorderRgb: '213 196 161',
  inputFocus: '#458588',
  inputFocusRgb: '69 133 136',
  inputPlaceholder: '#7c6f64',
  inputPlaceholderRgb: '124 111 100',
  
  /** Table */
  tableHeaderBg: '#fbf1c7',
  tableHeaderBgRgb: '251 241 199',
  tableRowHover: '#f2e5bc',
  tableRowHoverRgb: '242 229 188',
  tableRowSelected: '#ebdbb2',
  tableRowSelectedRgb: '235 219 178',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#d5c4a1',
  badgeNeutralBgRgb: '213 196 161',
  badgeNeutralText: '#282828',
  badgeNeutralTextRgb: '40 40 40',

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
  info: '#458588',             // Gruvbox blue
  infoRgb: '69 133 136',
  infoSoft: '#fbf1c7',
  infoSoftRgb: '251 241 199',
  
  neutral: '#7c6f64',          // dark4
  neutralRgb: '124 111 100',
  
  mutedPurple: '#b16286',      // Gruvbox purple
  mutedPurpleRgb: '177 98 134',
};
