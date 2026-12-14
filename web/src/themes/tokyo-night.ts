/**
 * Tokyo Night Theme - Complete Color System
 * 
 * 基于 Tokyo Night 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/folke/tokyo.nvim
 */

import type { ThemeConfig } from '../themes-new';

export const tokyoNight: ThemeConfig = {
  name: 'tokyo-night',
  description: 'Deep blue-black backgrounds with vibrant neon accents, inspired by Tokyo city lights',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#1a1b26',           // 最底层：dark
  canvasRgb: '26 27 38',
  surface: '#24283b',          // 第二层：dark2 (表面)
  surfaceRgb: '36 40 59',
  surfaceMuted: '#1f2335',     // 第三层：稍暗的表面
  surfaceMutedRgb: '31 35 53',
  surfaceRaised: '#292e42',    // 第四层：浮起元素（cursorline）
  surfaceRaisedRgb: '41 46 66',
  surfaceOverlay: '#343a52',   // 第五层：最高层 overlay
  surfaceOverlayRgb: '52 58 82',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#c0caf5',              // 主要文字：foreground
  inkRgb: '192 202 245',
  inkSoft: '#a9b1d6',          // 次要文字：fg_dark
  inkSoftRgb: '169 177 214',
  inkMuted: '#565f89',         // 提示文字：comment
  inkMutedRgb: '86 95 137',
  inkDisabled: '#414868',      // 禁用文字：terminal_black
  inkDisabledRgb: '65 72 104',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#414868',           // 一般边框：terminal_black
  borderRgb: '65 72 104',
  borderSubtle: '#24283b',     // 细分隔线：dark2
  borderSubtleRgb: '36 40 59',
  borderStrong: '#545c7e',     // 强调边框：visual
  borderStrongRgb: '84 92 126',
  borderFocus: '#7aa2f7',      // Focus 边框：blue (neon)
  borderFocusRgb: '122 162 247',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#16161e',          // 侧边栏背景：darker
  sidebarRgb: '22 22 30',
  sidebarSurface: '#24283b',   // 侧边栏内区域：dark2
  sidebarSurfaceRgb: '36 40 59',
  sidebarText: '#c0caf5',      // 侧边栏文字：foreground
  sidebarTextRgb: '192 202 245',
  sidebarItemHover: '#292e42', // 导航项 hover：cursorline
  sidebarItemHoverRgb: '41 46 66',
  sidebarItemActive: '#7aa2f7', // 导航项 active：blue
  sidebarItemActiveRgb: '122 162 247',

  // ============================================
  // Accent（品牌色 - Tokyo Night 用蓝色作为主色）
  // ============================================
  accent: '#7aa2f7',           // 主色：blue (neon)
  accentRgb: '122 162 247',
  accentHover: '#5d8cdf',      // hover：稍暗的 blue
  accentHoverRgb: '93 140 223',
  accentActive: '#4a7bcf',     // active：更暗
  accentActiveRgb: '74 123 207',
  accentSoft: '#292e42',       // 柔和背景：cursorline
  accentSoftRgb: '41 46 66',
  accentSoftHover: '#343a52',  // 柔和背景 hover：overlay
  accentSoftHoverRgb: '52 58 82',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Tokyo Night bright_green */
  success: '#9ece6a',
  successRgb: '158 206 106',
  successSoft: '#24283b',      // 用 dark2 作为背景
  successSoftRgb: '36 40 59',
  successBorder: '#73daca',    // cyan-green (border)
  successBorderRgb: '115 218 170',
  
  /** 错误：Tokyo Night bright_red */
  error: '#f7768e',
  errorRgb: '247 118 142',
  errorSoft: '#24283b',
  errorSoftRgb: '36 40 59',
  errorBorder: '#db4b4b',      // red (border)
  errorBorderRgb: '219 75 75',
  
  /** 运行中：Tokyo Night yellow */
  running: '#e0af68',
  runningRgb: '224 175 104',
  runningSoft: '#24283b',
  runningSoftRgb: '36 40 59',
  runningBorder: '#c79658',    // darker yellow
  runningBorderRgb: '199 150 88',
  
  /** 警告：Tokyo Night orange */
  warning: '#ff9e64',
  warningRgb: '255 158 100',
  warningSoft: '#24283b',
  warningSoftRgb: '36 40 59',
  warningBorder: '#e68a5a',    // darker orange
  warningBorderRgb: '230 138 90',
  
  /** 等待中：用 Tokyo Night 的 gray */
  pending: '#565f89',
  pendingRgb: '86 95 137',
  pendingSoft: '#24283b',
  pendingSoftRgb: '36 40 59',
  
  /** 排队中：用类似的 gray */
  queued: '#414868',
  queuedRgb: '65 72 104',
  queuedSoft: '#24283b',
  queuedSoftRgb: '36 40 59',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#7aa2f7',
  buttonPrimaryRgb: '122 162 247',
  buttonPrimaryHover: '#5d8cdf',
  buttonPrimaryHoverRgb: '93 140 223',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#24283b',
  buttonSecondaryRgb: '36 40 59',
  buttonSecondaryHover: '#292e42',
  buttonSecondaryHoverRgb: '41 46 66',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#24283b',
  buttonGhostHoverRgb: '36 40 59',
  
  /** 卡片 */
  cardBg: '#24283b',
  cardBgRgb: '36 40 59',
  cardBorder: '#414868',
  cardBorderRgb: '65 72 104',
  cardHover: '#292e42',
  cardHoverRgb: '41 46 66',
  
  /** 输入框 */
  inputBg: '#1f2335',
  inputBgRgb: '31 35 53',
  inputBorder: '#414868',
  inputBorderRgb: '65 72 104',
  inputFocus: '#7aa2f7',
  inputFocusRgb: '122 162 247',
  inputPlaceholder: '#565f89',
  inputPlaceholderRgb: '86 95 137',
  
  /** 表格 */
  tableHeaderBg: '#24283b',
  tableHeaderBgRgb: '36 40 59',
  tableRowHover: '#1f2335',
  tableRowHoverRgb: '31 35 53',
  tableRowSelected: '#292e42',
  tableRowSelectedRgb: '41 46 66',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#414868',
  badgeNeutralBgRgb: '65 72 104',
  badgeNeutralText: '#c0caf5',
  badgeNeutralTextRgb: '192 202 245',

  // ============================================
  // Shadows & Overlays（阴影和覆盖层）
  // ============================================
  shadowSm: '0 0 0',           // rgba(0, 0, 0, 0.05)
  shadowSmRgb: '0 0 0',
  shadowMd: '0 0 0',           // rgba(0, 0, 0, 0.1)
  shadowMdRgb: '0 0 0',
  shadowLg: '0 0 0',           // rgba(0, 0, 0, 0.15)
  shadowLgRgb: '0 0 0',
  overlayBg: '0 0 0',          // rgba(0, 0, 0, 0.5)
  overlayBgRgb: '0 0 0',
  backdrop: '0 0 0',           // rgba(0, 0, 0, 0.3)
  backdropRgb: '0 0 0',

  // ============================================
  // Semantic Extras（额外语义色）
  // ============================================
  info: '#7dcfff',             // Tokyo Night cyan
  infoRgb: '125 207 255',
  infoSoft: '#24283b',
  infoSoftRgb: '36 40 59',
  
  neutral: '#565f89',          // comment gray
  neutralRgb: '86 95 137',
  
  mutedPurple: '#bb9af7',      // Tokyo Night bright purple
  mutedPurpleRgb: '187 154 247',
};
