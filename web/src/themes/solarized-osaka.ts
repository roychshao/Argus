/**
 * Solarized Osaka Theme - Complete Color System
 * 
 * 基于 Solarized Osaka 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/craftzdog/solarized-osaka.nvim
 */

import type { ThemeConfig } from '../themes-new';

export const solarizedOsaka: ThemeConfig = {
  name: 'solarized-osaka',
  description: 'Solarized-inspired dark theme with deep teal backgrounds and warm accents',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#00141a',           // 最底层：base02 (deep teal)
  canvasRgb: '0 20 26',
  surface: '#00212b',          // 第二层：base01
  surfaceRgb: '0 33 43',
  surfaceMuted: '#002831',     // 第三层：base03 (darker)
  surfaceMutedRgb: '0 40 49',
  surfaceRaised: '#003642',    // 第四层：浮起元素
  surfaceRaisedRgb: '0 54 66',
  surfaceOverlay: '#004455',   // 第五层：最高层
  surfaceOverlayRgb: '0 68 85',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#ebcb8b',              // 主要文字：base8 (yellow)
  inkRgb: '235 203 139',
  inkSoft: '#b58900',          // 次要文字：base9 (orange)
  inkSoftRgb: '181 137 0',
  inkMuted: '#657b83',         // 提示文字：base00
  inkMutedRgb: '101 123 131',
  inkDisabled: '#586e75',      // 禁用文字：base01
  inkDisabledRgb: '88 110 117',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#0d4b5e',           // 一般边框：teal border
  borderRgb: '13 75 94',
  borderSubtle: '#00212b',     // 细分隔线：base01
  borderSubtleRgb: '0 33 43',
  borderStrong: '#2aa198',     // 强调边框：cyan
  borderStrongRgb: '42 161 152',
  borderFocus: '#268bd2',      // Focus 边框：blue
  borderFocusRgb: '38 139 210',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#00141a',          // 侧边栏背景：base02
  sidebarRgb: '0 20 26',
  sidebarSurface: '#00212b',   // 侧边栏内区域：base01
  sidebarSurfaceRgb: '0 33 43',
  sidebarText: '#ebcb8b',      // 侧边栏文字：base8
  sidebarTextRgb: '235 203 139',
  sidebarItemHover: '#002831', // 导航项 hover：base03
  sidebarItemHoverRgb: '0 40 49',
  sidebarItemActive: '#268bd2', // 导航项 active：blue
  sidebarItemActiveRgb: '38 139 210',

  // ============================================
  // Accent（品牌色 - Solarized 用 cyan/teal 作为主色）
  // ============================================
  accent: '#2aa198',           // 主色：cyan (Solarized cyan)
  accentRgb: '42 161 152',
  accentHover: '#23857d',      // hover：稍暗的 cyan
  accentHoverRgb: '35 133 125',
  accentActive: '#1a6b64',     // active：更暗
  accentActiveRgb: '26 107 100',
  accentSoft: '#002831',       // 柔和背景：base03
  accentSoftRgb: '0 40 49',
  accentSoftHover: '#003642',  // 柔和背景 hover
  accentSoftHoverRgb: '0 54 66',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Solarized green */
  success: '#859900',
  successRgb: '133 153 0',
  successSoft: '#00212b',      // 用 base01 作为背景
  successSoftRgb: '0 33 43',
  successBorder: '#6b7d00',    // darker green
  successBorderRgb: '107 125 0',
  
  /** 错误：Solarized red */
  error: '#dc322f',
  errorRgb: '220 50 47',
  errorSoft: '#00212b',
  errorSoftRgb: '0 33 43',
  errorBorder: '#b32821',      // darker red
  errorBorderRgb: '179 40 33',
  
  /** 运行中：Solarized yellow */
  running: '#b58900',
  runningRgb: '181 137 0',
  runningSoft: '#00212b',
  runningSoftRgb: '0 33 43',
  runningBorder: '#947000',    // darker yellow
  runningBorderRgb: '148 112 0',
  
  /** 警告：Solarized orange */
  warning: '#cb4b16',
  warningRgb: '203 75 22',
  warningSoft: '#00212b',
  warningSoftRgb: '0 33 43',
  warningBorder: '#a63d12',    // darker orange
  warningBorderRgb: '166 61 18',
  
  /** 等待中：用 Solarized 的 violet */
  pending: '#6c71c4',
  pendingRgb: '108 113 196',
  pendingSoft: '#00212b',
  pendingSoftRgb: '0 33 43',
  
  /** 排队中：用类似的 magenta */
  queued: '#d33682',
  queuedRgb: '211 54 130',
  queuedSoft: '#00212b',
  queuedSoftRgb: '0 33 43',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#2aa198',
  buttonPrimaryRgb: '42 161 152',
  buttonPrimaryHover: '#23857d',
  buttonPrimaryHoverRgb: '35 133 125',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#00212b',
  buttonSecondaryRgb: '0 33 43',
  buttonSecondaryHover: '#002831',
  buttonSecondaryHoverRgb: '0 40 49',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#00212b',
  buttonGhostHoverRgb: '0 33 43',
  
  /** 卡片 */
  cardBg: '#00212b',
  cardBgRgb: '0 33 43',
  cardBorder: '#0d4b5e',
  cardBorderRgb: '13 75 94',
  cardHover: '#002831',
  cardHoverRgb: '0 40 49',
  
  /** 输入框 */
  inputBg: '#00141a',
  inputBgRgb: '0 20 26',
  inputBorder: '#0d4b5e',
  inputBorderRgb: '13 75 94',
  inputFocus: '#268bd2',
  inputFocusRgb: '38 139 210',
  inputPlaceholder: '#586e75',
  inputPlaceholderRgb: '88 110 117',
  
  /** 表格 */
  tableHeaderBg: '#00212b',
  tableHeaderBgRgb: '0 33 43',
  tableRowHover: '#002831',
  tableRowHoverRgb: '0 40 49',
  tableRowSelected: '#003642',
  tableRowSelectedRgb: '0 54 66',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#0d4b5e',
  badgeNeutralBgRgb: '13 75 94',
  badgeNeutralText: '#ebcb8b',
  badgeNeutralTextRgb: '235 203 139',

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
  info: '#268bd2',             // Solarized blue
  infoRgb: '38 139 210',
  infoSoft: '#00212b',
  infoSoftRgb: '0 33 43',
  
  neutral: '#657b83',          // base00
  neutralRgb: '101 123 131',
  
  mutedPurple: '#6c71c4',      // Solarized violet
  mutedPurpleRgb: '108 113 196',
};
