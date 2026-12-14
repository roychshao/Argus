/**
 * Monokai Pro Theme - Complete Color System
 * 
 * 基于 Monokai Pro 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://monokai.pro/
 */

import type { ThemeConfig } from '../themes-new';

export const monokaiPro: ThemeConfig = {
  name: 'monokai-pro',
  description: 'Modern Monokai with refined contrast and vibrant syntax colors',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#2d2a2e',           // 最底层：background
  canvasRgb: '45 42 46',
  surface: '#403e41',          // 第二层：background-alt
  surfaceRgb: '64 62 65',
  surfaceMuted: '#363437',     // 第三层：稍暗
  surfaceMutedRgb: '54 52 55',
  surfaceRaised: '#525055',    // 第四层：浮起元素
  surfaceRaisedRgb: '82 80 85',
  surfaceOverlay: '#646267',   // 第五层：最高层
  surfaceOverlayRgb: '100 98 103',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#fcfcfa',              // 主要文字：foreground
  inkRgb: '252 252 250',
  inkSoft: '#e8e8e5',          // 次要文字：稍暗的 fg
  inkSoftRgb: '232 232 229',
  inkMuted: '#939293',         // 提示文字：comment
  inkMutedRgb: '147 146 147',
  inkDisabled: '#727072',      // 禁用文字：comment-dark
  inkDisabledRgb: '114 112 114',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#575b60',           // 一般边框
  borderRgb: '87 91 96',
  borderSubtle: '#403e41',     // 细分隔线：background-alt
  borderSubtleRgb: '64 62 65',
  borderStrong: '#6e6d70',     // 强调边框
  borderStrongRgb: '110 109 112',
  borderFocus: '#ffd866',      // Focus 边框：yellow
  borderFocusRgb: '255 216 102',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#221f22',          // 侧边栏背景： darker
  sidebarRgb: '34 31 34',
  sidebarSurface: '#403e41',   // 侧边栏内区域：background-alt
  sidebarSurfaceRgb: '64 62 65',
  sidebarText: '#fcfcfa',      // 侧边栏文字：foreground
  sidebarTextRgb: '252 252 250',
  sidebarItemHover: '#525055', // 导航项 hover
  sidebarItemHoverRgb: '82 80 85',
  sidebarItemActive: '#ffd866', // 导航项 active：yellow
  sidebarItemActiveRgb: '255 216 102',

  // ============================================
  // Accent（品牌色 - Monokai 用黄色作为主色）
  // ============================================
  accent: '#ffd866',           // 主色：yellow
  accentRgb: '255 216 102',
  accentHover: '#ebc65a',      // hover：稍暗的 yellow
  accentHoverRgb: '235 198 90',
  accentActive: '#d4b44e',     // active：更暗
  accentActiveRgb: '212 180 78',
  accentSoft: '#525055',       // 柔和背景
  accentSoftRgb: '82 80 85',
  accentSoftHover: '#646267',  // 柔和背景 hover
  accentSoftHoverRgb: '100 98 103',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Monokai green */
  success: '#a9dc76',
  successRgb: '169 220 118',
  successSoft: '#403e41',      // 用 background-alt 作为背景
  successSoftRgb: '64 62 65',
  successBorder: '#87b55e',    // darker green
  successBorderRgb: '135 181 94',
  
  /** 错误：Monokai pink/red */
  error: '#ff6188',
  errorRgb: '255 97 136',
  errorSoft: '#403e41',
  errorSoftRgb: '64 62 65',
  errorBorder: '#e0456b',      // darker pink
  errorBorderRgb: '224 69 107',
  
  /** 运行中：Monokai orange */
  running: '#fc9867',
  runningRgb: '252 152 103',
  runningSoft: '#403e41',
  runningSoftRgb: '64 62 65',
  runningBorder: '#e07d4f',    // darker orange
  runningBorderRgb: '224 125 79',
  
  /** 警告：Monokai yellow (同 accent) */
  warning: '#ffd866',
  warningRgb: '255 216 102',
  warningSoft: '#403e41',
  warningSoftRgb: '64 62 65',
  warningBorder: '#ebc65a',    // darker yellow
  warningBorderRgb: '235 198 90',
  
  /** 等待中：用 Monokai 的 purple */
  pending: '#ab9df2',
  pendingRgb: '171 157 242',
  pendingSoft: '#403e41',
  pendingSoftRgb: '64 62 65',
  
  /** 排队中：用类似的 cyan */
  queued: '#78dce8',
  queuedRgb: '120 220 232',
  queuedSoft: '#403e41',
  queuedSoftRgb: '64 62 65',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#ffd866',
  buttonPrimaryRgb: '255 216 102',
  buttonPrimaryHover: '#ebc65a',
  buttonPrimaryHoverRgb: '235 198 90',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#403e41',
  buttonSecondaryRgb: '64 62 65',
  buttonSecondaryHover: '#525055',
  buttonSecondaryHoverRgb: '82 80 85',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#403e41',
  buttonGhostHoverRgb: '64 62 65',
  
  /** 卡片 */
  cardBg: '#403e41',
  cardBgRgb: '64 62 65',
  cardBorder: '#575b60',
  cardBorderRgb: '87 91 96',
  cardHover: '#525055',
  cardHoverRgb: '82 80 85',
  
  /** 输入框 */
  inputBg: '#2d2a2e',
  inputBgRgb: '45 42 46',
  inputBorder: '#575b60',
  inputBorderRgb: '87 91 96',
  inputFocus: '#ffd866',
  inputFocusRgb: '255 216 102',
  inputPlaceholder: '#939293',
  inputPlaceholderRgb: '147 146 147',
  
  /** 表格 */
  tableHeaderBg: '#403e41',
  tableHeaderBgRgb: '64 62 65',
  tableRowHover: '#525055',
  tableRowHoverRgb: '82 80 85',
  tableRowSelected: '#646267',
  tableRowSelectedRgb: '100 98 103',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#575b60',
  badgeNeutralBgRgb: '87 91 96',
  badgeNeutralText: '#fcfcfa',
  badgeNeutralTextRgb: '252 252 250',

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
  info: '#78dce8',             // Monokai cyan
  infoRgb: '120 220 232',
  infoSoft: '#403e41',
  infoSoftRgb: '64 62 65',
  
  neutral: '#939293',          // comment
  neutralRgb: '147 146 147',
  
  mutedPurple: '#ab9df2',      // Monokai purple
  mutedPurpleRgb: '171 157 242',
};
