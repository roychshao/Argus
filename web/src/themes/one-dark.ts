/**
 * One Dark Theme - Complete Color System
 * 
 * 基于 One Dark (Atom/VSCode) 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/atom/one-dark-syntax
 */

import type { ThemeConfig } from '../themes-new';

export const oneDark: ThemeConfig = {
  name: 'one-dark',
  description: 'Atom One Dark theme with balanced contrast and subtle colors',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#282c34',           // 最底层：background
  canvasRgb: '40 44 52',
  surface: '#323842',          // 第二层：lighter background
  surfaceRgb: '50 56 66',
  surfaceMuted: '#2c313c',     // 第三层：稍暗
  surfaceMutedRgb: '44 49 60',
  surfaceRaised: '#3a3f4b',    // 第四层：浮起元素
  surfaceRaisedRgb: '58 63 75',
  surfaceOverlay: '#4b5263',   // 第五层：最高层
  surfaceOverlayRgb: '75 82 99',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#abb2bf',              // 主要文字：foreground
  inkRgb: '171 178 191',
  inkSoft: '#97979d',          // 次要文字：稍暗的 fg
  inkSoftRgb: '151 151 157',
  inkMuted: '#5c6370',         // 提示文字：comment
  inkMutedRgb: '92 99 112',
  inkDisabled: '#4b5263',      // 禁用文字： darker
  inkDisabledRgb: '75 82 99',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#3e4451',           // 一般边框
  borderRgb: '62 68 81',
  borderSubtle: '#323842',     // 细分隔线
  borderSubtleRgb: '50 56 66',
  borderStrong: '#4b5263',     // 强调边框
  borderStrongRgb: '75 82 99',
  borderFocus: '#61afef',      // Focus 边框：blue
  borderFocusRgb: '97 175 239',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#21252b',          // 侧边栏背景： darker
  sidebarRgb: '33 37 43',
  sidebarSurface: '#323842',   // 侧边栏内区域
  sidebarSurfaceRgb: '50 56 66',
  sidebarText: '#abb2bf',      // 侧边栏文字：foreground
  sidebarTextRgb: '171 178 191',
  sidebarItemHover: '#3a3f4b', // 导航项 hover
  sidebarItemHoverRgb: '58 63 75',
  sidebarItemActive: '#61afef', // 导航项 active：blue
  sidebarItemActiveRgb: '97 175 239',

  // ============================================
  // Accent（品牌色 - One Dark 用蓝色作为主色）
  // ============================================
  accent: '#61afef',           // 主色：blue
  accentRgb: '97 175 239',
  accentHover: '#5299d7',      // hover：稍暗的 blue
  accentHoverRgb: '82 153 215',
  accentActive: '#4383bf',     // active：更暗
  accentActiveRgb: '67 131 191',
  accentSoft: '#3a3f4b',       // 柔和背景
  accentSoftRgb: '58 63 75',
  accentSoftHover: '#4b5263',  // 柔和背景 hover
  accentSoftHoverRgb: '75 82 99',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：One Dark green */
  success: '#98c379',
  successRgb: '152 195 121',
  successSoft: '#323842',      // 用 lighter background 作为背景
  successSoftRgb: '50 56 66',
  successBorder: '#7da668',    // darker green
  successBorderRgb: '125 166 104',
  
  /** 错误：One Dark red */
  error: '#e06c75',
  errorRgb: '224 108 117',
  errorSoft: '#323842',
  errorSoftRgb: '50 56 66',
  errorBorder: '#be5a63',      // darker red
  errorBorderRgb: '190 90 99',
  
  /** 运行中：One Dark yellow */
  running: '#e5c07b',
  runningRgb: '229 192 123',
  runningSoft: '#323842',
  runningSoftRgb: '50 56 66',
  runningBorder: '#c4a467',    // darker yellow
  runningBorderRgb: '196 164 103',
  
  /** 警告：One Dark orange */
  warning: '#d19a66',
  warningRgb: '209 154 102',
  warningSoft: '#323842',
  warningSoftRgb: '50 56 66',
  warningBorder: '#b58255',    // darker orange
  warningBorderRgb: '181 130 85',
  
  /** 等待中：用 One Dark 的 purple */
  pending: '#c678dd',
  pendingRgb: '198 120 221',
  pendingSoft: '#323842',
  pendingSoftRgb: '50 56 66',
  
  /** 排队中：用类似的 cyan */
  queued: '#56b6c2',
  queuedRgb: '86 182 194',
  queuedSoft: '#323842',
  queuedSoftRgb: '50 56 66',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#61afef',
  buttonPrimaryRgb: '97 175 239',
  buttonPrimaryHover: '#5299d7',
  buttonPrimaryHoverRgb: '82 153 215',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#323842',
  buttonSecondaryRgb: '50 56 66',
  buttonSecondaryHover: '#3a3f4b',
  buttonSecondaryHoverRgb: '58 63 75',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#323842',
  buttonGhostHoverRgb: '50 56 66',
  
  /** 卡片 */
  cardBg: '#323842',
  cardBgRgb: '50 56 66',
  cardBorder: '#3e4451',
  cardBorderRgb: '62 68 81',
  cardHover: '#3a3f4b',
  cardHoverRgb: '58 63 75',
  
  /** 输入框 */
  inputBg: '#282c34',
  inputBgRgb: '40 44 52',
  inputBorder: '#3e4451',
  inputBorderRgb: '62 68 81',
  inputFocus: '#61afef',
  inputFocusRgb: '97 175 239',
  inputPlaceholder: '#5c6370',
  inputPlaceholderRgb: '92 99 112',
  
  /** 表格 */
  tableHeaderBg: '#323842',
  tableHeaderBgRgb: '50 56 66',
  tableRowHover: '#3a3f4b',
  tableRowHoverRgb: '58 63 75',
  tableRowSelected: '#4b5263',
  tableRowSelectedRgb: '75 82 99',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#3e4451',
  badgeNeutralBgRgb: '62 68 81',
  badgeNeutralText: '#abb2bf',
  badgeNeutralTextRgb: '171 178 191',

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
  info: '#56b6c2',             // One Dark cyan
  infoRgb: '86 182 194',
  infoSoft: '#323842',
  infoSoftRgb: '50 56 66',
  
  neutral: '#5c6370',          // comment
  neutralRgb: '92 99 112',
  
  mutedPurple: '#c678dd',      // One Dark purple
  mutedPurpleRgb: '198 120 221',
};
