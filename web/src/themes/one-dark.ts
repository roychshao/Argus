/**
 * One Dark Theme - Complete Color System
 * 
 * Based on the One Dark (Atom/VSCode) original color scheme, extended to a complete 134-field system
 * Reference: https://github.com/atom/one-dark-syntax
 */

import type { ThemeConfig } from '../themes-new';

export const oneDark: ThemeConfig = {
  name: 'one-dark',
  description: 'Atom One Dark theme with balanced contrast and subtle colors',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#282c34',           // Bottom layer: background
  canvasRgb: '40 44 52',
  surface: '#323842',          // Second layer: lighter background
  surfaceRgb: '50 56 66',
  surfaceMuted: '#2c313c',     // Third layer: slightly darker
  surfaceMutedRgb: '44 49 60',
  surfaceRaised: '#3a3f4b',    // Fourth layer: raised element
  surfaceRaisedRgb: '58 63 75',
  surfaceOverlay: '#4b5263',   // Fifth layer: top layer
  surfaceOverlayRgb: '75 82 99',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#abb2bf',              // Primary text: foreground
  inkRgb: '171 178 191',
  inkSoft: '#97979d',          // Secondary text: slightly darker fg
  inkSoftRgb: '151 151 157',
  inkMuted: '#5c6370',         // Hint text: comment
  inkMutedRgb: '92 99 112',
  inkDisabled: '#4b5263',      // Disabled text:  darker
  inkDisabledRgb: '75 82 99',

  // ============================================
  // Borders
  // ============================================
  border: '#3e4451',           // General border
  borderRgb: '62 68 81',
  borderSubtle: '#323842',     // Subtle divider
  borderSubtleRgb: '50 56 66',
  borderStrong: '#4b5263',     // Strong border
  borderStrongRgb: '75 82 99',
  borderFocus: '#61afef',      // Focus border: blue
  borderFocusRgb: '97 175 239',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#21252b',          // Sidebar background:  darker
  sidebarRgb: '33 37 43',
  sidebarSurface: '#323842',   // Sidebar inner area
  sidebarSurfaceRgb: '50 56 66',
  sidebarText: '#abb2bf',      // Sidebar text: foreground
  sidebarTextRgb: '171 178 191',
  sidebarItemHover: '#3a3f4b', // Nav item hover
  sidebarItemHoverRgb: '58 63 75',
  sidebarItemActive: '#61afef', // Nav item active: blue
  sidebarItemActiveRgb: '97 175 239',

  // ============================================
  // Accent (brand color - One Dark uses blue as primary)
  // ============================================
  accent: '#61afef',           // Primary color: blue
  accentRgb: '97 175 239',
  accentHover: '#5299d7',      // hover: slightly darker blue
  accentHoverRgb: '82 153 215',
  accentActive: '#4383bf',     // active: darker
  accentActiveRgb: '67 131 191',
  accentSoft: '#3a3f4b',       // Soft background
  accentSoftRgb: '58 63 75',
  accentSoftHover: '#4b5263',  // Soft background hover
  accentSoftHoverRgb: '75 82 99',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: One Dark green */
  success: '#98c379',
  successRgb: '152 195 121',
  successSoft: '#323842',      // Use lighter background as background
  successSoftRgb: '50 56 66',
  successBorder: '#7da668',    // darker green
  successBorderRgb: '125 166 104',
  
  /** Error: One Dark red */
  error: '#e06c75',
  errorRgb: '224 108 117',
  errorSoft: '#323842',
  errorSoftRgb: '50 56 66',
  errorBorder: '#be5a63',      // darker red
  errorBorderRgb: '190 90 99',
  
  /** Running: One Dark yellow */
  running: '#e5c07b',
  runningRgb: '229 192 123',
  runningSoft: '#323842',
  runningSoftRgb: '50 56 66',
  runningBorder: '#c4a467',    // darker yellow
  runningBorderRgb: '196 164 103',
  
  /** Warning: One Dark orange */
  warning: '#d19a66',
  warningRgb: '209 154 102',
  warningSoft: '#323842',
  warningSoftRgb: '50 56 66',
  warningBorder: '#b58255',    // darker orange
  warningBorderRgb: '181 130 85',
  
  /** Pending: use One Dark’s purple */
  pending: '#c678dd',
  pendingRgb: '198 120 221',
  pendingSoft: '#323842',
  pendingSoftRgb: '50 56 66',
  
  /** Queued: use a similar cyan */
  queued: '#56b6c2',
  queuedRgb: '86 182 194',
  queuedSoft: '#323842',
  queuedSoftRgb: '50 56 66',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#61afef',
  buttonPrimaryRgb: '97 175 239',
  buttonPrimaryHover: '#5299d7',
  buttonPrimaryHoverRgb: '82 153 215',
  
  /** Secondary button: use surface */
  buttonSecondary: '#323842',
  buttonSecondaryRgb: '50 56 66',
  buttonSecondaryHover: '#3a3f4b',
  buttonSecondaryHoverRgb: '58 63 75',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#323842',
  buttonGhostHoverRgb: '50 56 66',
  
  /** Card */
  cardBg: '#323842',
  cardBgRgb: '50 56 66',
  cardBorder: '#3e4451',
  cardBorderRgb: '62 68 81',
  cardHover: '#3a3f4b',
  cardHoverRgb: '58 63 75',
  
  /** Input */
  inputBg: '#282c34',
  inputBgRgb: '40 44 52',
  inputBorder: '#3e4451',
  inputBorderRgb: '62 68 81',
  inputFocus: '#61afef',
  inputFocusRgb: '97 175 239',
  inputPlaceholder: '#5c6370',
  inputPlaceholderRgb: '92 99 112',
  
  /** Table */
  tableHeaderBg: '#323842',
  tableHeaderBgRgb: '50 56 66',
  tableRowHover: '#3a3f4b',
  tableRowHoverRgb: '58 63 75',
  tableRowSelected: '#4b5263',
  tableRowSelectedRgb: '75 82 99',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#3e4451',
  badgeNeutralBgRgb: '62 68 81',
  badgeNeutralText: '#abb2bf',
  badgeNeutralTextRgb: '171 178 191',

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
  info: '#56b6c2',             // One Dark cyan
  infoRgb: '86 182 194',
  infoSoft: '#323842',
  infoSoftRgb: '50 56 66',
  
  neutral: '#5c6370',          // comment
  neutralRgb: '92 99 112',
  
  mutedPurple: '#c678dd',      // One Dark purple
  mutedPurpleRgb: '198 120 221',
};
