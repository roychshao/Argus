/**
 * Nord Theme - Complete Color System
 * 
 * Based on the Nord original color scheme, extended to a complete 134-field system
 * Reference: https://www.nordtheme.com/
 */

import type { ThemeConfig } from '../themes-new';

export const nord: ThemeConfig = {
  name: 'nord',
  description: 'Arctic, north-bluish color palette optimized for readability and long-term use',

  // ============================================
  // Background Layers
  // ============================================
  canvas: '#2e3440',           // Bottom layer: nord0 (polar night)
  canvasRgb: '46 52 64',
  surface: '#3b4252',          // Second layer: nord1
  surfaceRgb: '59 66 82',
  surfaceMuted: '#434c5e',     // Third layer: nord2
  surfaceMutedRgb: '67 76 94',
  surfaceRaised: '#4c566a',    // Fourth layer: nord3 (raised element)
  surfaceRaisedRgb: '76 86 106',
  surfaceOverlay: '#5e81ac',   // Fifth layer: nord10 (top layer)
  surfaceOverlayRgb: '94 129 172',

  // ============================================
  // Text Hierarchy
  // ============================================
  ink: '#eceff4',              // Primary text: nord6 (snow storm)
  inkRgb: '236 239 244',
  inkSoft: '#e5e9f0',          // Secondary text: nord5
  inkSoftRgb: '229 233 240',
  inkMuted: '#d8dee9',         // Hint text: nord4
  inkMutedRgb: '216 222 233',
  inkDisabled: '#8fbcbb',      // Disabled text: nord7 (frost)
  inkDisabledRgb: '143 188 187',

  // ============================================
  // Borders
  // ============================================
  border: '#4c566a',           // General border: nord3
  borderRgb: '76 86 106',
  borderSubtle: '#3b4252',     // Subtle divider: nord1
  borderSubtleRgb: '59 66 82',
  borderStrong: '#5e81ac',     // Strong border: nord10
  borderStrongRgb: '94 129 172',
  borderFocus: '#88c0d0',      // Focus border: nord8 (frost cyan)
  borderFocusRgb: '136 192 208',

  // ============================================
  // Sidebar
  // ============================================
  sidebar: '#2e3440',          // Sidebar background: nord0
  sidebarRgb: '46 52 64',
  sidebarSurface: '#3b4252',   // Sidebar inner area: nord1
  sidebarSurfaceRgb: '59 66 82',
  sidebarText: '#eceff4',      // Sidebar text: nord6
  sidebarTextRgb: '236 239 244',
  sidebarItemHover: '#434c5e', // Nav item hover: nord2
  sidebarItemHoverRgb: '67 76 94',
  sidebarItemActive: '#88c0d0', // Nav item active: nord8
  sidebarItemActiveRgb: '136 192 208',

  // ============================================
  // Accent (brand color - Nord uses teal as primary)
  // ============================================
  accent: '#88c0d0',           // Primary color: nord8 (frost cyan)
  accentRgb: '136 192 208',
  accentHover: '#81a1c1',      // hover: nord9 (blue)
  accentHoverRgb: '129 161 193',
  accentActive: '#5e81ac',     // active: nord10
  accentActiveRgb: '94 129 172',
  accentSoft: '#434c5e',       // Soft background: nord2
  accentSoftRgb: '67 76 94',
  accentSoftHover: '#4c566a',  // Soft background hover: nord3
  accentSoftHoverRgb: '76 86 106',

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // ============================================
  
  /** Success: Nord green (nord14) */
  success: '#a3be8c',
  successRgb: '163 190 140',
  successSoft: '#3b4252',      // Use nord1 as background
  successSoftRgb: '59 66 82',
  successBorder: '#8fbcbb',    // nord7 (border)
  successBorderRgb: '143 188 187',
  
  /** Error: Nord red (nord11) */
  error: '#bf616a',
  errorRgb: '191 97 106',
  errorSoft: '#3b4252',
  errorSoftRgb: '59 66 82',
  errorBorder: '#d08770',      // nord12 (orange-red border)
  errorBorderRgb: '208 135 112',
  
  /** Running: Nord yellow (nord13) */
  running: '#ebcb8b',
  runningRgb: '235 203 139',
  runningSoft: '#3b4252',
  runningSoftRgb: '59 66 82',
  runningBorder: '#d08770',    // nord12
  runningBorderRgb: '208 135 112',
  
  /** Warning: Nord orange (nord12) */
  warning: '#d08770',
  warningRgb: '208 135 112',
  warningSoft: '#3b4252',
  warningSoftRgb: '59 66 82',
  warningBorder: '#bf616a',    // nord11 (red border)
  warningBorderRgb: '191 97 106',
  
  /** Pending: use Nord’s purple */
  pending: '#b48ead',
  pendingRgb: '180 142 173',
  pendingSoft: '#3b4252',
  pendingSoftRgb: '59 66 82',
  
  /** Queued: use a similar purple */
  queued: '#8fbcbb',
  queuedRgb: '143 188 187',
  queuedSoft: '#3b4252',
  queuedSoftRgb: '59 66 82',

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button: use accent */
  buttonPrimary: '#88c0d0',
  buttonPrimaryRgb: '136 192 208',
  buttonPrimaryHover: '#81a1c1',
  buttonPrimaryHoverRgb: '129 161 193',
  
  /** Secondary button: use surface */
  buttonSecondary: '#3b4252',
  buttonSecondaryRgb: '59 66 82',
  buttonSecondaryHover: '#434c5e',
  buttonSecondaryHoverRgb: '67 76 94',
  
  /** Ghost button: transparent */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#3b4252',
  buttonGhostHoverRgb: '59 66 82',
  
  /** Card */
  cardBg: '#3b4252',
  cardBgRgb: '59 66 82',
  cardBorder: '#4c566a',
  cardBorderRgb: '76 86 106',
  cardHover: '#434c5e',
  cardHoverRgb: '67 76 94',
  
  /** Input */
  inputBg: '#2e3440',
  inputBgRgb: '46 52 64',
  inputBorder: '#4c566a',
  inputBorderRgb: '76 86 106',
  inputFocus: '#88c0d0',
  inputFocusRgb: '136 192 208',
  inputPlaceholder: '#d8dee9',
  inputPlaceholderRgb: '216 222 233',
  
  /** Table */
  tableHeaderBg: '#3b4252',
  tableHeaderBgRgb: '59 66 82',
  tableRowHover: '#434c5e',
  tableRowHoverRgb: '67 76 94',
  tableRowSelected: '#4c566a',
  tableRowSelectedRgb: '76 86 106',
  
  /** Badge/Chip neutral */
  badgeNeutralBg: '#4c566a',
  badgeNeutralBgRgb: '76 86 106',
  badgeNeutralText: '#eceff4',
  badgeNeutralTextRgb: '236 239 244',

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
  info: '#8fbcbb',             // Nord7 frost
  infoRgb: '143 188 187',
  infoSoft: '#3b4252',
  infoSoftRgb: '59 66 82',
  
  neutral: '#4c566a',          // Nord3
  neutralRgb: '76 86 106',
  
  mutedPurple: '#b48ead',      // Nord15 purple
  mutedPurpleRgb: '180 142 173',
};
