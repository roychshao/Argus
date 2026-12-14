/**
 * Argus Theme Configuration System
 * 
 * 设计原则：
 * 1. 每个主题需要完整的颜色层次（5-7层背景、4层文字、3层边框）
 * 2. 每个颜色都有明确的用途（用在什么组件、什么状态）
 * 3. 状态颜色需要完整（primary/soft/border 三件套）
 * 4. 组件特定颜色（按钮、卡片、输入框、表格）
 * 5. 交互状态完整（hover/active/focus/disabled）
 */

export interface ThemeConfig {
  // ============================================
  // Background Layers（背景层次 - 从底到顶）
  // ============================================
  
  /** 最底层：页面主背景 */
  canvas: string;
  canvasRgb: string;
  
  /** 第二层：主要容器背景（cards, panels） */
  surface: string;
  surfaceRgb: string;
  
  /** 第三层：次要区域（disabled sections, muted areas） */
  surfaceMuted: string;
  surfaceMutedRgb: string;
  
  /** 第四层：浮起元素（modals, dropdowns, popovers） */
  surfaceRaised: string;
  surfaceRaisedRgb: string;
  
  /** 第五层：最高层 overlay（tooltips, context menus） */
  surfaceOverlay: string;
  surfaceOverlayRgb: string;

  // ============================================
  // Text Hierarchy（文字层次 - 从主到次）
  // ============================================
  
  /** 主要文字：标题、重要内容 */
  ink: string;
  inkRgb: string;
  
  /** 次要文字：描述、副标题 */
  inkSoft: string;
  inkSoftRgb: string;
  
  /** 提示文字：labels、hints、placeholders */
  inkMuted: string;
  inkMutedRgb: string;
  
  /** 禁用状态文字 */
  inkDisabled: string;
  inkDisabledRgb: string;

  // ============================================
  // Borders（边框 - 从细到粗）
  // ============================================
  
  /** 一般边框：卡片、容器 */
  border: string;
  borderRgb: string;
  
  /** 细分隔线：dividers、separators */
  borderSubtle: string;
  borderSubtleRgb: string;
  
  /** 强调边框：重要容器、active 状态 */
  borderStrong: string;
  borderStrongRgb: string;
  
  /** Focus 边框：输入框 focus 状态 */
  borderFocus: string;
  borderFocusRgb: string;

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  
  /** 侧边栏背景 */
  sidebar: string;
  sidebarRgb: string;
  
  /** 侧边栏内卡片/区域背景 */
  sidebarSurface: string;
  sidebarSurfaceRgb: string;
  
  /** 侧边栏文字 */
  sidebarText: string;
  sidebarTextRgb: string;
  
  /** 导航项 hover 背景 */
  sidebarItemHover: string;
  sidebarItemHoverRgb: string;
  
  /** 导航项 active/selected 背景 */
  sidebarItemActive: string;
  sidebarItemActiveRgb: string;

  // ============================================
  // Accent（品牌色 - 主色调）
  // ============================================
  
  /** 主色：主按钮、links、active 状态 */
  accent: string;
  accentRgb: string;
  
  /** 主色 hover */
  accentHover: string;
  accentHoverRgb: string;
  
  /** 主色 active/pressed */
  accentActive: string;
  accentActiveRgb: string;
  
  /** 主色柔和背景：次要按钮背景、选中状态背景 */
  accentSoft: string;
  accentSoftRgb: string;
  
  /** 主色柔和背景 hover */
  accentSoftHover: string;
  accentSoftHoverRgb: string;

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // 每个状态都有：primary（主色）、soft（背景）、border（边框）
  // ============================================
  
  /** 成功状态：完成、通过 */
  success: string;
  successRgb: string;
  successSoft: string;
  successSoftRgb: string;
  successBorder: string;
  successBorderRgb: string;
  
  /** 错误状态：失败、错误 */
  error: string;
  errorRgb: string;
  errorSoft: string;
  errorSoftRgb: string;
  errorBorder: string;
  errorBorderRgb: string;
  
  /** 运行状态：进行中 */
  running: string;
  runningRgb: string;
  runningSoft: string;
  runningSoftRgb: string;
  runningBorder: string;
  runningBorderRgb: string;
  
  /** 警告状态：需要注意 */
  warning: string;
  warningRgb: string;
  warningSoft: string;
  warningSoftRgb: string;
  warningBorder: string;
  warningBorderRgb: string;
  
  /** 等待状态：queued、scheduled */
  pending: string;
  pendingRgb: string;
  pendingSoft: string;
  pendingSoftRgb: string;
  
  /** 排队状态：在队列中 */
  queued: string;
  queuedRgb: string;
  queuedSoft: string;
  queuedSoftRgb: string;

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮（CTA） */
  buttonPrimary: string;
  buttonPrimaryRgb: string;
  buttonPrimaryHover: string;
  buttonPrimaryHoverRgb: string;
  
  /** 次要按钮 */
  buttonSecondary: string;
  buttonSecondaryRgb: string;
  buttonSecondaryHover: string;
  buttonSecondaryHoverRgb: string;
  
  /** Ghost 按钮（透明背景） */
  buttonGhost: string;
  buttonGhostRgb: string;
  buttonGhostHover: string;
  buttonGhostHoverRgb: string;
  
  /** 卡片 */
  cardBg: string;
  cardBgRgb: string;
  cardBorder: string;
  cardBorderRgb: string;
  cardHover: string;
  cardHoverRgb: string;
  
  /** 输入框 */
  inputBg: string;
  inputBgRgb: string;
  inputBorder: string;
  inputBorderRgb: string;
  inputFocus: string;
  inputFocusRgb: string;
  inputPlaceholder: string;
  inputPlaceholderRgb: string;
  
  /** 表格 */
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
  // Shadows & Overlays（阴影和覆盖层）
  // ============================================
  
  /** 小阴影：subtle elevation */
  shadowSm: string;
  shadowSmRgb: string;
  
  /** 中阴影：卡片、dropdowns */
  shadowMd: string;
  shadowMdRgb: string;
  
  /** 大阴影：modals */
  shadowLg: string;
  shadowLgRgb: string;
  
  /** Overlay 背景 */
  overlayBg: string;
  overlayBgRgb: string;
  
  /** 全屏 backdrop（modal 背景） */
  backdrop: string;
  backdropRgb: string;

  // ============================================
  // Semantic Extras（额外语义色）
  // ============================================
  
  /** 信息色：提示、说明 */
  info: string;
  infoRgb: string;
  infoSoft: string;
  infoSoftRgb: string;
  
  /** 中性色：默认、未分类 */
  neutral: string;
  neutralRgb: string;
  
  /** 紫色：特殊标记 */
  mutedPurple: string;
  mutedPurpleRgb: string;

  // ============================================
  // Metadata
  // ============================================
  
  /** 主题名称 */
  name: string;
  
  /** 主题描述 */
  description: string;
}

// ============================================
// Theme Registry
// ============================================

export const themes: Record<string, ThemeConfig> = {
  // 主题将在这里定义
  // 每个主题需要完整实现上述所有颜色字段
};

// ============================================
// Theme Application
// ============================================

let currentThemeName = 'gruvbox-dark';

/**
 * 应用主题到 CSS variables
 * 所有颜色都通过 CSS variables，切换主题时自动更新
 */
export function applyTheme(themeName: string): void {
  const theme = themes[themeName];
  if (!theme) {
    console.warn(`Theme "${themeName}" not found`);
    return;
  }
  
  applyThemeToCSS(theme);
  currentThemeName = themeName;
  
  // 保存到 localStorage
  try {
    localStorage.setItem('argus-theme', themeName);
  } catch (e) {
    // localStorage 不可用（隐私模式等），忽略
  }
}

/**
 * 获取当前主题名称
 */
export function getCurrentTheme(): string {
  return localStorage.getItem('argus-theme') || currentThemeName;
}

/**
 * 将主题配置应用到 CSS variables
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
