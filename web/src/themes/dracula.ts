/**
 * Dracula Theme - Complete Color System
 * 
 * 基于 Dracula 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://draculatheme.com/
 */

import type { ThemeConfig } from '../themes-new';

export const dracula: ThemeConfig = {
  name: 'dracula',
  description: "Dark theme with vibrant colors that's easy on the eyes, optimized for long coding sessions",

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#282a36',           // 最底层：Background
  canvasRgb: '40 42 54',
  surface: '#343746',          // 第二层：Current Line
  surfaceRgb: '52 55 70',
  surfaceMuted: '#2d2f3c',     // 第三层：稍暗的背景
  surfaceMutedRgb: '45 47 60',
  surfaceRaised: '#44475a',    // 第四层：Selection (浮起元素)
  surfaceRaisedRgb: '68 71 90',
  surfaceOverlay: '#5a5f7a',   // 第五层：更亮的 overlay
  surfaceOverlayRgb: '90 95 122',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#f8f8f2',              // 主要文字：Foreground
  inkRgb: '248 248 242',
  inkSoft: '#e8e8e0',          // 次要文字：稍暗的 fg
  inkSoftRgb: '232 232 224',
  inkMuted: '#6272a4',         // 提示文字：Comment
  inkMutedRgb: '98 114 164',
  inkDisabled: '#44475a',      // 禁用文字：Selection
  inkDisabledRgb: '68 71 90',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#44475a',           // 一般边框：Selection
  borderRgb: '68 71 90',
  borderSubtle: '#343746',     // 细分隔线：Current Line
  borderSubtleRgb: '52 55 70',
  borderStrong: '#5a5f7a',     // 强调边框：更亮
  borderStrongRgb: '90 95 122',
  borderFocus: '#bd93f9',      // Focus 边框：Purple
  borderFocusRgb: '189 147 249',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#21222c',          // 侧边栏背景： darker
  sidebarRgb: '33 34 44',
  sidebarSurface: '#343746',   // 侧边栏内区域：Current Line
  sidebarSurfaceRgb: '52 55 70',
  sidebarText: '#f8f8f2',      // 侧边栏文字：Foreground
  sidebarTextRgb: '248 248 242',
  sidebarItemHover: '#44475a', // 导航项 hover：Selection
  sidebarItemHoverRgb: '68 71 90',
  sidebarItemActive: '#bd93f9', // 导航项 active：Purple
  sidebarItemActiveRgb: '189 147 249',

  // ============================================
  // Accent（品牌色 - Dracula 用紫色作为主色）
  // ============================================
  accent: '#bd93f9',           // 主色：Purple
  accentRgb: '189 147 249',
  accentHover: '#a67ee0',      // hover：稍暗的 purple
  accentHoverRgb: '166 126 224',
  accentActive: '#8f69c7',     // active：更暗
  accentActiveRgb: '143 105 199',
  accentSoft: '#44475a',       // 柔和背景：Selection
  accentSoftRgb: '68 71 90',
  accentSoftHover: '#5a5f7a',  // 柔和背景 hover：更亮
  accentSoftHoverRgb: '90 95 122',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Dracula green */
  success: '#50fa7b',
  successRgb: '80 250 123',
  successSoft: '#343746',      // 用 Current Line 作为背景
  successSoftRgb: '52 55 70',
  successBorder: '#42d666',    // darker green
  successBorderRgb: '66 214 102',
  
  /** 错误：Dracula red */
  error: '#ff5555',
  errorRgb: '255 85 85',
  errorSoft: '#343746',
  errorSoftRgb: '52 55 70',
  errorBorder: '#e04444',      // darker red
  errorBorderRgb: '224 68 68',
  
  /** 运行中：Dracula yellow */
  running: '#f1fa8c',
  runningRgb: '241 250 140',
  runningSoft: '#343746',
  runningSoftRgb: '52 55 70',
  runningBorder: '#d9e07a',    // darker yellow
  runningBorderRgb: '217 224 122',
  
  /** 警告：Dracula orange */
  warning: '#ffb86c',
  warningRgb: '255 184 108',
  warningSoft: '#343746',
  warningSoftRgb: '52 55 70',
  warningBorder: '#e6a15c',    // darker orange
  warningBorderRgb: '230 161 92',
  
  /** 等待中：用 Dracula 的 cyan */
  pending: '#8be9fd',
  pendingRgb: '139 233 253',
  pendingSoft: '#343746',
  pendingSoftRgb: '52 55 70',
  
  /** 排队中：用类似的 pink */
  queued: '#ff79c6',
  queuedRgb: '255 121 198',
  queuedSoft: '#343746',
  queuedSoftRgb: '52 55 70',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#bd93f9',
  buttonPrimaryRgb: '189 147 249',
  buttonPrimaryHover: '#a67ee0',
  buttonPrimaryHoverRgb: '166 126 224',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#343746',
  buttonSecondaryRgb: '52 55 70',
  buttonSecondaryHover: '#44475a',
  buttonSecondaryHoverRgb: '68 71 90',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#343746',
  buttonGhostHoverRgb: '52 55 70',
  
  /** 卡片 */
  cardBg: '#343746',
  cardBgRgb: '52 55 70',
  cardBorder: '#44475a',
  cardBorderRgb: '68 71 90',
  cardHover: '#44475a',
  cardHoverRgb: '68 71 90',
  
  /** 输入框 */
  inputBg: '#282a36',
  inputBgRgb: '40 42 54',
  inputBorder: '#44475a',
  inputBorderRgb: '68 71 90',
  inputFocus: '#bd93f9',
  inputFocusRgb: '189 147 249',
  inputPlaceholder: '#6272a4',
  inputPlaceholderRgb: '98 114 164',
  
  /** 表格 */
  tableHeaderBg: '#343746',
  tableHeaderBgRgb: '52 55 70',
  tableRowHover: '#44475a',
  tableRowHoverRgb: '68 71 90',
  tableRowSelected: '#5a5f7a',
  tableRowSelectedRgb: '90 95 122',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#44475a',
  badgeNeutralBgRgb: '68 71 90',
  badgeNeutralText: '#f8f8f2',
  badgeNeutralTextRgb: '248 248 242',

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
  info: '#8be9fd',             // Dracula cyan
  infoRgb: '139 233 253',
  infoSoft: '#343746',
  infoSoftRgb: '52 55 70',
  
  neutral: '#6272a4',          // Comment
  neutralRgb: '98 114 164',
  
  mutedPurple: '#ff79c6',      // Dracula pink
  mutedPurpleRgb: '255 121 198',
};
