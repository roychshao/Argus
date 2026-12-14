/**
 * Dracula Theme - Complete Color System
 * 
 * Based on the Dracula original color scheme, extended to a complete 134-field system
 * Reference: https://draculatheme.com/
 */

import type { ThemeConfig } from '../themes-new';

export const dracula: ThemeConfig = {
  name: 'dracula',
  description: "Dark theme with vibrant colors that's easy on the eyes, optimized for long coding sessions",

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#282a36',           // Bottom layer: Background
  canvasRgb: '40 42 54',
  surface: '#343746',          // Second layer: Current Line
  surfaceRgb: '52 55 70',
  surfaceMuted: '#2d2f3c',     // Third layer: slightly darker background
  surfaceMutedRgb: '45 47 60',
  surfaceRaised: '#44475a',    // Fourth layer: Selection (raised element)
  surfaceRaisedRgb: '68 71 90',
  surfaceOverlay: '#5a5f7a',   // Fifth layer: brighter overlay
  surfaceOverlayRgb: '90 95 122',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#f8f8f2',              // Primary text: Foreground
  inkRgb: '248 248 242',
  inkSoft: '#e8e8e0',          // Secondary text: slightly darker fg
  inkSoftRgb: '232 232 224',
  inkMuted: '#6272a4',         // Hint text: Comment
  inkMutedRgb: '98 114 164',
  inkDisabled: '#44475a',      // Disabled text: Selection
  inkDisabledRgb: '68 71 90',

  // ============================================
  // Borders
  // ============================================
  border: '#44475a',           // General border: Selection
  borderRgb: '68 71 90',
  borderSubtle: '#343746',     // Subtle divider: Current Line
  borderSubtleRgb: '52 55 70',
  borderStrong: '#5a5f7a',     // Strong border: brighter
  borderStrongRgb: '90 95 122',
  borderFocus: '#bd93f9',      // Focus border: Purple
  borderFocusRgb: '189 147 249',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#21222c',          // Sidebar background:  darker
  sidebarRgb: '33 34 44',
  sidebarSurface: '#343746',   // Sidebar inner area: Current Line
  sidebarSurfaceRgb: '52 55 70',
  sidebarText: '#f8f8f2',      // Sidebar text: Foreground
  sidebarTextRgb: '248 248 242',
  sidebarItemHover: '#44475a', // Nav item hover: Selection
  sidebarItemHoverRgb: '68 71 90',
  sidebarItemActive: '#bd93f9', // Nav item active: Purple
  sidebarItemActiveRgb: '189 147 249',

  // ============================================
  // Accent (brand color - Dracula uses purple as primary)
  // ============================================
  accent: '#bd93f9',           // Primary color: Purple
  accentRgb: '189 147 249',
  accentHover: '#a67ee0',      // hover: slightly darker purple
  accentHoverRgb: '166 126 224',
  accentActive: '#8f69c7',     // active: darker
  accentActiveRgb: '143 105 199',
  accentSoft: '#44475a',       // Soft background: Selection
  accentSoftRgb: '68 71 90',
  accentSoftHover: '#5a5f7a',  // Soft background hover: brighter
  accentSoftHoverRgb: '90 95 122',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Dracula green */
  success: '#50fa7b',
  successRgb: '80 250 123',
  successSoft: '#343746',      // Use Current Line as background
  successSoftRgb: '52 55 70',
  successBorder: '#42d666',    // darker green
  successBorderRgb: '66 214 102',
  
  /** Error: Dracula red */
  error: '#ff5555',
  errorRgb: '255 85 85',
  errorSoft: '#343746',
  errorSoftRgb: '52 55 70',
  errorBorder: '#e04444',      // darker red
  errorBorderRgb: '224 68 68',
  
  /** Running: Dracula yellow */
  running: '#f1fa8c',
  runningRgb: '241 250 140',
  runningSoft: '#343746',
  runningSoftRgb: '52 55 70',
  runningBorder: '#d9e07a',    // darker yellow
  runningBorderRgb: '217 224 122',
  
  /** Warning: Dracula orange */
  warning: '#ffb86c',
  warningRgb: '255 184 108',
  warningSoft: '#343746',
  warningSoftRgb: '52 55 70',
  warningBorder: '#e6a15c',    // darker orange
  warningBorderRgb: '230 161 92',
  
  /** Pending: use Dracula’s cyan */
  pending: '#8be9fd',
  pendingRgb: '139 233 253',
  pendingSoft: '#343746',
  pendingSoftRgb: '52 55 70',
  
  /** Queued: use a similar pink */
  queued: '#ff79c6',
  queuedRgb: '255 121 198',
  queuedSoft: '#343746',
  queuedSoftRgb: '52 55 70',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#bd93f9',
  buttonPrimaryRgb: '189 147 249',
  buttonPrimaryHover: '#a67ee0',
  buttonPrimaryHoverRgb: '166 126 224',
  
  /** Secondary button: use surface */
  buttonSecondary: '#343746',
  buttonSecondaryRgb: '52 55 70',
  buttonSecondaryHover: '#44475a',
  buttonSecondaryHoverRgb: '68 71 90',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#343746',
  buttonGhostHoverRgb: '52 55 70',
  
  /** Card */
  cardBg: '#343746',
  cardBgRgb: '52 55 70',
  cardBorder: '#44475a',
  cardBorderRgb: '68 71 90',
  cardHover: '#44475a',
  cardHoverRgb: '68 71 90',
  
  /** Input */
  inputBg: '#282a36',
  inputBgRgb: '40 42 54',
  inputBorder: '#44475a',
  inputBorderRgb: '68 71 90',
  inputFocus: '#bd93f9',
  inputFocusRgb: '189 147 249',
  inputPlaceholder: '#6272a4',
  inputPlaceholderRgb: '98 114 164',
  
  /** Table */
  tableHeaderBg: '#343746',
  tableHeaderBgRgb: '52 55 70',
  tableRowHover: '#44475a',
  tableRowHoverRgb: '68 71 90',
  tableRowSelected: '#5a5f7a',
  tableRowSelectedRgb: '90 95 122',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#44475a',
  badgeNeutralBgRgb: '68 71 90',
  badgeNeutralText: '#f8f8f2',
  badgeNeutralTextRgb: '248 248 242',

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
  info: '#8be9fd',             // Dracula cyan
  infoRgb: '139 233 253',
  infoSoft: '#343746',
  infoSoftRgb: '52 55 70',
  
  neutral: '#6272a4',          // Comment
  neutralRgb: '98 114 164',
  
  mutedPurple: '#ff79c6',      // Dracula pink
  mutedPurpleRgb: '255 121 198',
};
