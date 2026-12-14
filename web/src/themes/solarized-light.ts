/**
 * Solarized Light Theme - Complete Color System
 * 
 * 基于 Solarized Light 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://ethanschoonover.com/solarized/
 */

import type { ThemeConfig } from '../themes-new';

export const solarizedLight: ThemeConfig = {
  name: 'solarized-light',
  description: 'Solarized light theme with precise cyan and olive accents on a warm white background',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#fdf6e3',           // 最底层：base3 (白底/cream)
  canvasRgb: '253 246 227',
  surface: '#eee8d5',          // 第二层：base2
  surfaceRgb: '238 232 213',
  surfaceMuted: '#e8dfc4',     // 第三层：稍暗
  surfaceMutedRgb: '232 223 196',
  surfaceRaised: '#d6cdb0',    // 第四层：base1 (浮起元素)
  surfaceRaisedRgb: '214 205 176',
  surfaceOverlay: '#93a1a1',   // 第五层：base01 (最高层)
  surfaceOverlayRgb: '147 161 161',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#657b83',              // 主要文字：base00 (深灰蓝)
  inkRgb: '101 123 131',
  inkSoft: '#586e75',          // 次要文字：base01
  inkSoftRgb: '88 110 117',
  inkMuted: '#839496',         // 提示文字：base0
  inkMutedRgb: '131 148 150',
  inkDisabled: '#93a1a1',      // 禁用文字：base01 (更淡)
  inkDisabledRgb: '147 161 161',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#93a1a1',           // 一般边框：base01
  borderRgb: '147 161 161',
  borderSubtle: '#eee8d5',     // 细分隔线：base2
  borderSubtleRgb: '238 232 213',
  borderStrong: '#839496',     // 强调边框：base0
  borderStrongRgb: '131 148 150',
  borderFocus: '#268bd2',      // Focus 边框：blue
  borderFocusRgb: '38 139 210',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#eee8d5',          // 侧边栏背景：base2
  sidebarRgb: '238 232 213',
  sidebarSurface: '#e8dfc4',   // 侧边栏内区域：稍暗
  sidebarSurfaceRgb: '232 223 196',
  sidebarText: '#657b83',      // 侧边栏文字：base00
  sidebarTextRgb: '101 123 131',
  sidebarItemHover: '#d6cdb0', // 导航项 hover：base1
  sidebarItemHoverRgb: '214 205 176',
  sidebarItemActive: '#268bd2', // 导航项 active：blue
  sidebarItemActiveRgb: '38 139 210',

  // ============================================
  // Accent（品牌色 - Solarized Light 用 blue 作为主色）
  // ============================================
  accent: '#268bd2',           // 主色：blue
  accentRgb: '38 139 210',
  accentHover: '#2076b8',      // hover：更深的 blue
  accentHoverRgb: '32 118 184',
  accentActive: '#1a619e',     // active：最深
  accentActiveRgb: '26 97 158',
  accentSoft: '#eee8d5',       // 柔和背景：base2
  accentSoftRgb: '238 232 213',
  accentSoftHover: '#e8dfc4',  // 柔和背景 hover
  accentSoftHoverRgb: '232 223 196',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Solarized Light green */
  success: '#859900',
  successRgb: '133 153 0',
  successSoft: '#eee8d5',      // 用 base2 作为背景
  successSoftRgb: '238 232 213',
  successBorder: '#6b7d00',    // darker green
  successBorderRgb: '107 125 0',
  
  /** 错误：Solarized Light red */
  error: '#dc322f',
  errorRgb: '220 50 47',
  errorSoft: '#eee8d5',
  errorSoftRgb: '238 232 213',
  errorBorder: '#b32821',      // darker red
  errorBorderRgb: '179 40 33',
  
  /** 运行中：Solarized Light yellow */
  running: '#b58900',
  runningRgb: '181 137 0',
  runningSoft: '#eee8d5',
  runningSoftRgb: '238 232 213',
  runningBorder: '#947000',    // darker yellow
  runningBorderRgb: '148 112 0',
  
  /** 警告：Solarized Light orange */
  warning: '#cb4b16',
  warningRgb: '203 75 22',
  warningSoft: '#eee8d5',
  warningSoftRgb: '238 232 213',
  warningBorder: '#a63d12',    // darker orange
  warningBorderRgb: '166 61 18',
  
  /** 等待中：用 Solarized 的 violet */
  pending: '#6c71c4',
  pendingRgb: '108 113 196',
  pendingSoft: '#eee8d5',
  pendingSoftRgb: '238 232 213',
  
  /** 排队中：用类似的 magenta */
  queued: '#d33682',
  queuedRgb: '211 54 130',
  queuedSoft: '#eee8d5',
  queuedSoftRgb: '238 232 213',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#268bd2',
  buttonPrimaryRgb: '38 139 210',
  buttonPrimaryHover: '#2076b8',
  buttonPrimaryHoverRgb: '32 118 184',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#eee8d5',
  buttonSecondaryRgb: '238 232 213',
  buttonSecondaryHover: '#e8dfc4',
  buttonSecondaryHoverRgb: '232 223 196',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#eee8d5',
  buttonGhostHoverRgb: '238 232 213',
  
  /** 卡片 */
  cardBg: '#eee8d5',
  cardBgRgb: '238 232 213',
  cardBorder: '#93a1a1',
  cardBorderRgb: '147 161 161',
  cardHover: '#e8dfc4',
  cardHoverRgb: '232 223 196',
  
  /** 输入框 */
  inputBg: '#fdf6e3',
  inputBgRgb: '253 246 227',
  inputBorder: '#93a1a1',
  inputBorderRgb: '147 161 161',
  inputFocus: '#268bd2',
  inputFocusRgb: '38 139 210',
  inputPlaceholder: '#839496',
  inputPlaceholderRgb: '131 148 150',
  
  /** 表格 */
  tableHeaderBg: '#eee8d5',
  tableHeaderBgRgb: '238 232 213',
  tableRowHover: '#e8dfc4',
  tableRowHoverRgb: '232 223 196',
  tableRowSelected: '#d6cdb0',
  tableRowSelectedRgb: '214 205 176',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#93a1a1',
  badgeNeutralBgRgb: '147 161 161',
  badgeNeutralText: '#fdf6e3',
  badgeNeutralTextRgb: '253 246 227',

  // ============================================
  // Shadows & Overlays（阴影和覆盖层）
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
  // Semantic Extras（额外语义色）
  // ============================================
  info: '#2aa198',             // Solarized cyan
  infoRgb: '42 161 152',
  infoSoft: '#eee8d5',
  infoSoftRgb: '238 232 213',
  
  neutral: '#839496',          // base0
  neutralRgb: '131 148 150',
  
  mutedPurple: '#6c71c4',      // Solarized violet
  mutedPurpleRgb: '108 113 196',
};
