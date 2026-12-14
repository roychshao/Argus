/**
 * Argus Theme Configuration System
 * 
 * Design principles:
 * 1. Each theme needs a complete color hierarchy (5-7 background layers, 4 text layers, 3 border layers)
 * 2. Every color has a clear purpose (which component, which state it is used in)
 * 3. Status colors must be complete (the primary/soft/border trio)
 * 4. Component-specific colors (buttons, cards, inputs, tables)
 * 5. Complete interactive states (hover/active/focus/disabled)
 */

export interface ThemeConfig {
  // ============================================
  // Background Layers (bottom to top)
  // ============================================
  
  /** Bottom layer: main page background */
  canvas: string;
  canvasRgb: string;
  
  /** Second layer: main container background (cards, panels) */
  surface: string;
  surfaceRgb: string;
  
  /** Third layer: secondary areas (disabled sections, muted areas) */
  surfaceMuted: string;
  surfaceMutedRgb: string;
  
  /** Fourth layer: raised elements (modals, dropdowns, popovers) */
  surfaceRaised: string;
  surfaceRaisedRgb: string;
  
  /** Fifth layer: top-layer overlay (tooltips, context menus) */
  surfaceOverlay: string;
  surfaceOverlayRgb: string;

  // ============================================
  // Text Hierarchy (primary to secondary)
  // ============================================
  
  /** Primary text: titles, important content */
  ink: string;
  inkRgb: string;
  
  /** Secondary text: descriptions, subtitles */
  inkSoft: string;
  inkSoftRgb: string;
  
  /** Hint text: labels, hints, placeholders */
  inkMuted: string;
  inkMutedRgb: string;
  
  /** Disabled-state text */
  inkDisabled: string;
  inkDisabledRgb: string;

  // ============================================
  // Borders (subtle to strong)
  // ============================================
  
  /** General border: cards, containers */
  border: string;
  borderRgb: string;
  
  /** Subtle divider: dividers, separators */
  borderSubtle: string;
  borderSubtleRgb: string;
  
  /** Strong border: important containers, active state */
  borderStrong: string;
  borderStrongRgb: string;
  
  /** Focus border: input focus state */
  borderFocus: string;
  borderFocusRgb: string;

  // ============================================
  // Sidebar
  // ============================================
  
  /** Sidebar background */
  sidebar: string;
  sidebarRgb: string;
  
  /** Card/area background inside the sidebar */
  sidebarSurface: string;
  sidebarSurfaceRgb: string;
  
  /** Sidebar text */
  sidebarText: string;
  sidebarTextRgb: string;
  
  /** Nav item hover background */
  sidebarItemHover: string;
  sidebarItemHoverRgb: string;
  
  /** Nav item active/selected background */
  sidebarItemActive: string;
  sidebarItemActiveRgb: string;

  // ============================================
  // Accent (brand color - primary tone)
  // ============================================
  
  /** Primary color: primary buttons, links, active state */
  accent: string;
  accentRgb: string;
  
  /** Primary color hover */
  accentHover: string;
  accentHoverRgb: string;
  
  /** Primary color active/pressed */
  accentActive: string;
  accentActiveRgb: string;
  
  /** Primary color soft background: secondary button background, selected-state background */
  accentSoft: string;
  accentSoftRgb: string;
  
  /** Primary color soft background hover */
  accentSoftHover: string;
  accentSoftHoverRgb: string;

  // ============================================
  // Status Colors (each status has a primary/soft/border trio)
  // Every status has: primary (main color), soft (background), border (border)
  // ============================================
  
  /** Success state: done, passed */
  success: string;
  successRgb: string;
  successSoft: string;
  successSoftRgb: string;
  successBorder: string;
  successBorderRgb: string;
  
  /** Error state: failed, error */
  error: string;
  errorRgb: string;
  errorSoft: string;
  errorSoftRgb: string;
  errorBorder: string;
  errorBorderRgb: string;
  
  /** Running state: in progress */
  running: string;
  runningRgb: string;
  runningSoft: string;
  runningSoftRgb: string;
  runningBorder: string;
  runningBorderRgb: string;
  
  /** Warning state: needs attention */
  warning: string;
  warningRgb: string;
  warningSoft: string;
  warningSoftRgb: string;
  warningBorder: string;
  warningBorderRgb: string;
  
  /** Pending state: queued, scheduled */
  pending: string;
  pendingRgb: string;
  pendingSoft: string;
  pendingSoftRgb: string;
  
  /** Queued state: in the queue */
  queued: string;
  queuedRgb: string;
  queuedSoft: string;
  queuedSoftRgb: string;

  // ============================================
  // Component-Specific
  // ============================================
  
  /** Primary button (CTA) */
  buttonPrimary: string;
  buttonPrimaryRgb: string;
  buttonPrimaryHover: string;
  buttonPrimaryHoverRgb: string;
  
  /** Secondary button */
  buttonSecondary: string;
  buttonSecondaryRgb: string;
  buttonSecondaryHover: string;
  buttonSecondaryHoverRgb: string;
  
  /** Ghost button (transparent background) */
  buttonGhost: string;
  buttonGhostRgb: string;
  buttonGhostHover: string;
  buttonGhostHoverRgb: string;
  
  /** Card */
  cardBg: string;
  cardBgRgb: string;
  cardBorder: string;
  cardBorderRgb: string;
  cardHover: string;
  cardHoverRgb: string;
  
  /** Input */
  inputBg: string;
  inputBgRgb: string;
  inputBorder: string;
  inputBorderRgb: string;
  inputFocus: string;
  inputFocusRgb: string;
  inputPlaceholder: string;
  inputPlaceholderRgb: string;
  
  /** Table */
  tableHeaderBg: string;
  tableHeaderBgRgb: string;
  tableRowHover: string;
  tableRowHoverRgb: string;
  tableRowSelected: string;
  tableRowSelectedRgb: string;
  
  /** Badge/Chip */
  badgeNeutralBg: string;
  badgeNeutralBgRgb: string;
  badgeNeutralText: string;
  badgeNeutralTextRgb: string;

  // ============================================
  // Shadows & Overlays
  // ============================================
  
  /** Small shadow: subtle elevation */
  shadowSm: string;
  shadowSmRgb: string;
  
  /** Medium shadow: cards, dropdowns */
  shadowMd: string;
  shadowMdRgb: string;
  
  /** Large shadow: modals */
  shadowLg: string;
  shadowLgRgb: string;
  
  /** Overlay background */
  overlayBg: string;
  overlayBgRgb: string;
  
  /** Full-screen backdrop (modal background) */
  backdrop: string;
  backdropRgb: string;

  // ============================================
  // Semantic Extras
  // ============================================
  
  /** Info color: hints, notes */
  info: string;
  infoRgb: string;
  infoSoft: string;
  infoSoftRgb: string;
  
  /** Neutral color: default, uncategorized */
  neutral: string;
  neutralRgb: string;
  
  /** Purple: special marks */
  mutedPurple: string;
  mutedPurpleRgb: string;

  // ============================================
  // Metadata
  // ============================================
  
  /** Theme name */
  name: string;
  
  /** Theme description */
  description: string;
}

// ============================================
// Theme Registry
// ============================================

export const themes: Record<string, ThemeConfig> = {
  // Themes will be defined here
  // Each theme must fully implement all the color fields above
};

// ============================================
// Theme Application
// ============================================

let currentThemeName = 'gruvbox-dark';

/**
 * Apply a theme to CSS variables
 * All colors go through CSS variables and update automatically when the theme switches
 */
export function applyTheme(themeName: string): void {
  const theme = themes[themeName];
  if (!theme) {
    console.warn(`Theme "${themeName}" not found`);
    return;
  }
  
  applyThemeToCSS(theme);
  currentThemeName = themeName;
  
  // Save to localStorage
  try {
    localStorage.setItem('argus-theme', themeName);
  } catch (e) {
    // localStorage unavailable (private mode, etc.), ignore
  }
}

/**
 * Get the current theme name
 */
export function getCurrentTheme(): string {
  return localStorage.getItem('argus-theme') || currentThemeName;
}

/**
 * Apply the theme configuration to CSS variables
 */
function applyThemeToCSS(theme: ThemeConfig): void {
  const root = document.documentElement;
  const themeName = theme.name;
  
  // Background layers
  root.style.setProperty('--color-canvas', theme.canvas);
  root.style.setProperty('--color-canvas-rgb', theme.canvasRgb);
  root.style.setProperty('--color-surface', theme.surface);
  root.style.setProperty('--color-surface-rgb', theme.surfaceRgb);
  root.style.setProperty('--color-surface-muted', theme.surfaceMuted);
  root.style.setProperty('--color-surface-muted-rgb', theme.surfaceMutedRgb);
  root.style.setProperty('--color-surface-raised', theme.surfaceRaised);
  root.style.setProperty('--color-surface-raised-rgb', theme.surfaceRaisedRgb);
  root.style.setProperty('--color-surface-overlay', theme.surfaceOverlay);
  root.style.setProperty('--color-surface-overlay-rgb', theme.surfaceOverlayRgb);
  
  // Text hierarchy
  root.style.setProperty('--color-ink', theme.ink);
  root.style.setProperty('--color-ink-rgb', theme.inkRgb);
  root.style.setProperty('--color-ink-soft', theme.inkSoft);
  root.style.setProperty('--color-ink-soft-rgb', theme.inkSoftRgb);
  root.style.setProperty('--color-ink-muted', theme.inkMuted);
  root.style.setProperty('--color-ink-muted-rgb', theme.inkMutedRgb);
  root.style.setProperty('--color-ink-disabled', theme.inkDisabled);
  root.style.setProperty('--color-ink-disabled-rgb', theme.inkDisabledRgb);
  
  // Borders
  root.style.setProperty('--color-border', theme.border);
  root.style.setProperty('--color-border-rgb', theme.borderRgb);
  root.style.setProperty('--color-border-subtle', theme.borderSubtle);
  root.style.setProperty('--color-border-subtle-rgb', theme.borderSubtleRgb);
  root.style.setProperty('--color-border-strong', theme.borderStrong);
  root.style.setProperty('--color-border-strong-rgb', theme.borderStrongRgb);
  root.style.setProperty('--color-border-focus', theme.borderFocus);
  root.style.setProperty('--color-border-focus-rgb', theme.borderFocusRgb);
  
  // Sidebar
  root.style.setProperty('--color-sidebar', theme.sidebar);
  root.style.setProperty('--color-sidebar-rgb', theme.sidebarRgb);
  root.style.setProperty('--color-sidebar-surface', theme.sidebarSurface);
  root.style.setProperty('--color-sidebar-surface-rgb', theme.sidebarSurfaceRgb);
  root.style.setProperty('--color-sidebar-text', theme.sidebarText);
  root.style.setProperty('--color-sidebar-text-rgb', theme.sidebarTextRgb);
  root.style.setProperty('--color-sidebar-item-hover', theme.sidebarItemHover);
  root.style.setProperty('--color-sidebar-item-hover-rgb', theme.sidebarItemHoverRgb);
  root.style.setProperty('--color-sidebar-item-active', theme.sidebarItemActive);
  root.style.setProperty('--color-sidebar-item-active-rgb', theme.sidebarItemActiveRgb);
  
  // Accent
  root.style.setProperty('--color-accent', theme.accent);
  root.style.setProperty('--color-accent-rgb', theme.accentRgb);
  root.style.setProperty('--color-accent-hover', theme.accentHover);
  root.style.setProperty('--color-accent-hover-rgb', theme.accentHoverRgb);
  root.style.setProperty('--color-accent-active', theme.accentActive);
  root.style.setProperty('--color-accent-active-rgb', theme.accentActiveRgb);
  root.style.setProperty('--color-accent-soft', theme.accentSoft);
  root.style.setProperty('--color-accent-soft-rgb', theme.accentSoftRgb);
  root.style.setProperty('--color-accent-soft-hover', theme.accentSoftHover);
  root.style.setProperty('--color-accent-soft-hover-rgb', theme.accentSoftHoverRgb);
  
  // Status colors (with soft and border variants)
  root.style.setProperty('--color-success', theme.success);
  root.style.setProperty('--color-success-rgb', theme.successRgb);
  root.style.setProperty('--color-success-soft', theme.successSoft);
  root.style.setProperty('--color-success-soft-rgb', theme.successSoftRgb);
  root.style.setProperty('--color-success-border', theme.successBorder);
  root.style.setProperty('--color-success-border-rgb', theme.successBorderRgb);
  
  root.style.setProperty('--color-error', theme.error);
  root.style.setProperty('--color-error-rgb', theme.errorRgb);
  root.style.setProperty('--color-error-soft', theme.errorSoft);
  root.style.setProperty('--color-error-soft-rgb', theme.errorSoftRgb);
  root.style.setProperty('--color-error-border', theme.errorBorder);
  root.style.setProperty('--color-error-border-rgb', theme.errorBorderRgb);
  
  root.style.setProperty('--color-running', theme.running);
  root.style.setProperty('--color-running-rgb', theme.runningRgb);
  root.style.setProperty('--color-running-soft', theme.runningSoft);
  root.style.setProperty('--color-running-soft-rgb', theme.runningSoftRgb);
  root.style.setProperty('--color-running-border', theme.runningBorder);
  root.style.setProperty('--color-running-border-rgb', theme.runningBorderRgb);
  
  root.style.setProperty('--color-warning', theme.warning);
  root.style.setProperty('--color-warning-rgb', theme.warningRgb);
  root.style.setProperty('--color-warning-soft', theme.warningSoft);
  root.style.setProperty('--color-warning-soft-rgb', theme.warningSoftRgb);
  root.style.setProperty('--color-warning-border', theme.warningBorder);
  root.style.setProperty('--color-warning-border-rgb', theme.warningBorderRgb);
  
  root.style.setProperty('--color-pending', theme.pending);
  root.style.setProperty('--color-pending-rgb', theme.pendingRgb);
  root.style.setProperty('--color-pending-soft', theme.pendingSoft);
  root.style.setProperty('--color-pending-soft-rgb', theme.pendingSoftRgb);
  
  root.style.setProperty('--color-queued', theme.queued);
  root.style.setProperty('--color-queued-rgb', theme.queuedRgb);
  root.style.setProperty('--color-queued-soft', theme.queuedSoft);
  root.style.setProperty('--color-queued-soft-rgb', theme.queuedSoftRgb);
  
  // Component-specific colors
  root.style.setProperty('--color-button-primary', theme.buttonPrimary);
  root.style.setProperty('--color-button-primary-rgb', theme.buttonPrimaryRgb);
  root.style.setProperty('--color-button-primary-hover', theme.buttonPrimaryHover);
  root.style.setProperty('--color-button-primary-hover-rgb', theme.buttonPrimaryHoverRgb);
  
  root.style.setProperty('--color-button-secondary', theme.buttonSecondary);
  root.style.setProperty('--color-button-secondary-rgb', theme.buttonSecondaryRgb);
  root.style.setProperty('--color-button-secondary-hover', theme.buttonSecondaryHover);
  root.style.setProperty('--color-button-secondary-hover-rgb', theme.buttonSecondaryHoverRgb);
  
  root.style.setProperty('--color-button-ghost', theme.buttonGhost);
  root.style.setProperty('--color-button-ghost-rgb', theme.buttonGhostRgb);
  root.style.setProperty('--color-button-ghost-hover', theme.buttonGhostHover);
  root.style.setProperty('--color-button-ghost-hover-rgb', theme.buttonGhostHoverRgb);
  
  root.style.setProperty('--color-card-bg', theme.cardBg);
  root.style.setProperty('--color-card-bg-rgb', theme.cardBgRgb);
  root.style.setProperty('--color-card-border', theme.cardBorder);
  root.style.setProperty('--color-card-border-rgb', theme.cardBorderRgb);
  root.style.setProperty('--color-card-hover', theme.cardHover);
  root.style.setProperty('--color-card-hover-rgb', theme.cardHoverRgb);
  
  root.style.setProperty('--color-input-bg', theme.inputBg);
  root.style.setProperty('--color-input-bg-rgb', theme.inputBgRgb);
  root.style.setProperty('--color-input-border', theme.inputBorder);
  root.style.setProperty('--color-input-border-rgb', theme.inputBorderRgb);
  root.style.setProperty('--color-input-focus', theme.inputFocus);
  root.style.setProperty('--color-input-focus-rgb', theme.inputFocusRgb);
  root.style.setProperty('--color-input-placeholder', theme.inputPlaceholder);
  root.style.setProperty('--color-input-placeholder-rgb', theme.inputPlaceholderRgb);
  
  root.style.setProperty('--color-table-header-bg', theme.tableHeaderBg);
  root.style.setProperty('--color-table-header-bg-rgb', theme.tableHeaderBgRgb);
  root.style.setProperty('--color-table-row-hover', theme.tableRowHover);
  root.style.setProperty('--color-table-row-hover-rgb', theme.tableRowHoverRgb);
  root.style.setProperty('--color-table-row-selected', theme.tableRowSelected);
  root.style.setProperty('--color-table-row-selected-rgb', theme.tableRowSelectedRgb);
  
  root.style.setProperty('--color-badge-neutral-bg', theme.badgeNeutralBg);
  root.style.setProperty('--color-badge-neutral-bg-rgb', theme.badgeNeutralBgRgb);
  root.style.setProperty('--color-badge-neutral-text', theme.badgeNeutralText);
  root.style.setProperty('--color-badge-neutral-text-rgb', theme.badgeNeutralTextRgb);
  
  // Shadows & overlays
  root.style.setProperty('--color-shadow-sm', theme.shadowSm);
  root.style.setProperty('--color-shadow-sm-rgb', theme.shadowSmRgb);
  root.style.setProperty('--color-shadow-md', theme.shadowMd);
  root.style.setProperty('--color-shadow-md-rgb', theme.shadowMdRgb);
  root.style.setProperty('--color-shadow-lg', theme.shadowLg);
  root.style.setProperty('--color-shadow-lg-rgb', theme.shadowLgRgb);
  root.style.setProperty('--color-overlay-bg', theme.overlayBg);
  root.style.setProperty('--color-overlay-bg-rgb', theme.overlayBgRgb);
  root.style.setProperty('--color-backdrop', theme.backdrop);
  root.style.setProperty('--color-backdrop-rgb', theme.backdropRgb);
  
  // Semantic extras
  root.style.setProperty('--color-info', theme.info);
  root.style.setProperty('--color-info-rgb', theme.infoRgb);
  root.style.setProperty('--color-info-soft', theme.infoSoft);
  root.style.setProperty('--color-info-soft-rgb', theme.infoSoftRgb);
  root.style.setProperty('--color-neutral', theme.neutral);
  root.style.setProperty('--color-neutral-rgb', theme.neutralRgb);
  root.style.setProperty('--color-muted-purple', theme.mutedPurple);
  root.style.setProperty('--color-muted-purple-rgb', theme.mutedPurpleRgb);
  
  // Store current theme name
  root.setAttribute('data-theme', themeName);
}
