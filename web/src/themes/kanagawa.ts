/**
 * Kanagawa Theme - Complete Color System
 * 
 * 基于 Kanagawa Wave 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/rebelot/kanagawa.nvim
 */

import type { ThemeConfig } from '../themes-new';

export const kanagawa: ThemeConfig = {
  name: 'kanagawa',
  description: 'Dark theme inspired by the Great Wave off Kanagawa, with deep blue backgrounds and warm accents',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#1f1f28',           // 最底层：sumiInk-0 ( darkest)
  canvasRgb: '31 31 40',
  surface: '#2a2a37',          // 第二层：sumiInk-1
  surfaceRgb: '42 42 55',
  surfaceMuted: '#22222e',     // 第三层：sumiInk0 ( darker)
  surfaceMutedRgb: '34 34 46',
  surfaceRaised: '#363646',    // 第四层：sumiInk-2 (浮起元素)
  surfaceRaisedRgb: '54 54 70',
  surfaceOverlay: '#434369',   // 第五层：waveBlue-1 (最高层)
  surfaceOverlayRgb: '67 67 105',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#dcd7ba',              // 主要文字：fujiWhite
  inkRgb: '220 215 186',
  inkSoft: '#c8c093',          // 次要文字：oldWhite
  inkSoftRgb: '200 192 147',
  inkMuted: '#727169',         // 提示文字：fujiGray
  inkMutedRgb: '114 113 105',
  inkDisabled: '#54546d',      // 禁用文字：sumiInk-4
  inkDisabledRgb: '84 84 109',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#54546d',           // 一般边框：sumiInk-4
  borderRgb: '84 84 109',
  borderSubtle: '#2a2a37',     // 细分隔线：sumiInk-1
  borderSubtleRgb: '42 42 55',
  borderStrong: '#6267a3',     // 强调边框：waveBlue-2
  borderStrongRgb: '98 103 163',
  borderFocus: '#7e9cd8',      // Focus 边框：crystalBlue
  borderFocusRgb: '126 156 216',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#16161d',          // 侧边栏背景：sumiInk0 ( darkest)
  sidebarRgb: '22 22 29',
  sidebarSurface: '#2a2a37',   // 侧边栏内区域：sumiInk-1
  sidebarSurfaceRgb: '42 42 55',
  sidebarText: '#dcd7ba',      // 侧边栏文字：fujiWhite
  sidebarTextRgb: '220 215 186',
  sidebarItemHover: '#363646', // 导航项 hover：sumiInk-2
  sidebarItemHoverRgb: '54 54 70',
  sidebarItemActive: '#7e9cd8', // 导航项 active：crystalBlue
  sidebarItemActiveRgb: '126 156 216',

  // ============================================
  // Accent（品牌色 - Kanagawa 用蓝色作为主色）
  // ============================================
  accent: '#7e9cd8',           // 主色：crystalBlue
  accentRgb: '126 156 216',
  accentHover: '#6b8bc4',      // hover：稍暗的 blue
  accentHoverRgb: '107 139 196',
  accentActive: '#5878b0',     // active：更暗
  accentActiveRgb: '88 120 176',
  accentSoft: '#363646',       // 柔和背景：sumiInk-2
  accentSoftRgb: '54 54 70',
  accentSoftHover: '#434369',  // 柔和背景 hover：waveBlue-1
  accentSoftHoverRgb: '67 67 105',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Kanagawa green (autumnGreen) */
  success: '#98bb6c',
  successRgb: '152 187 108',
  successSoft: '#2a2a37',      // 用 sumiInk-1 作为背景
  successSoftRgb: '42 42 55',
  successBorder: '#87a556',    // darker green (border)
  successBorderRgb: '135 165 86',
  
  /** 错误：Kanagawa red (autumnRed) */
  error: '#c34043',
  errorRgb: '195 64 67',
  errorSoft: '#2a2a37',
  errorSoftRgb: '42 42 55',
  errorBorder: '#e82424',      // samuraiRed (brighter)
  errorBorderRgb: '232 36 36',
  
  /** 运行中：Kanagawa yellow (carpYellow) */
  running: '#e6c384',
  runningRgb: '230 195 132',
  runningSoft: '#2a2a37',
  runningSoftRgb: '42 42 55',
  runningBorder: '#dca561',    // darker yellow
  runningBorderRgb: '220 165 97',
  
  /** 警告：Kanagawa orange (roninYellow) */
  warning: '#ffa066',
  warningRgb: '255 160 102',
  warningSoft: '#2a2a37',
  warningSoftRgb: '42 42 55',
  warningBorder: '#ff9e3b',    // brighter orange
  warningBorderRgb: '255 158 59',
  
  /** 等待中：用 Kanagawa 的 violet */
  pending: '#938aa9',
  pendingRgb: '147 138 169',
  pendingSoft: '#2a2a37',
  pendingSoftRgb: '42 42 55',
  
  /** 排队中：用类似的 blue */
  queued: '#7fb4ca',
  queuedRgb: '127 180 202',
  queuedSoft: '#2a2a37',
  queuedSoftRgb: '42 42 55',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#7e9cd8',
  buttonPrimaryRgb: '126 156 216',
  buttonPrimaryHover: '#6b8bc4',
  buttonPrimaryHoverRgb: '107 139 196',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#2a2a37',
  buttonSecondaryRgb: '42 42 55',
  buttonSecondaryHover: '#363646',
  buttonSecondaryHoverRgb: '54 54 70',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#2a2a37',
  buttonGhostHoverRgb: '42 42 55',
  
  /** 卡片 */
  cardBg: '#2a2a37',
  cardBgRgb: '42 42 55',
  cardBorder: '#54546d',
  cardBorderRgb: '84 84 109',
  cardHover: '#363646',
  cardHoverRgb: '54 54 70',
  
  /** 输入框 */
  inputBg: '#22222e',
  inputBgRgb: '34 34 46',
  inputBorder: '#54546d',
  inputBorderRgb: '84 84 109',
  inputFocus: '#7e9cd8',
  inputFocusRgb: '126 156 216',
  inputPlaceholder: '#727169',
  inputPlaceholderRgb: '114 113 105',
  
  /** 表格 */
  tableHeaderBg: '#2a2a37',
  tableHeaderBgRgb: '42 42 55',
  tableRowHover: '#363646',
  tableRowHoverRgb: '54 54 70',
  tableRowSelected: '#434369',
  tableRowSelectedRgb: '67 67 105',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#54546d',
  badgeNeutralBgRgb: '84 84 109',
  badgeNeutralText: '#dcd7ba',
  badgeNeutralTextRgb: '220 215 186',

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
  info: '#7fb4ca',             // Kanagawa springBlue
  infoRgb: '127 180 202',
  infoSoft: '#2a2a37',
  infoSoftRgb: '42 42 55',
  
  neutral: '#727169',          // fujiGray
  neutralRgb: '114 113 105',
  
  mutedPurple: '#957fb8',      // Kanagawa oniViolet
  mutedPurpleRgb: '149 127 184',
};
