/**
 * Everforest Theme - Complete Color System
 * 
 * 基于 Everforest 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/sainnhe/everforest
 */

import type { ThemeConfig } from '../themes-new';

export const everforest: ThemeConfig = {
  name: 'everforest',
  description: 'Green-ish dark theme with soft, contrasting colors designed to reduce contrast and make it easier to focus',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#2d353b',           // 最底层：bg0 (main background)
  canvasRgb: '45 53 59',
  surface: '#343f44',          // 第二层：bg1 (lighter background)
  surfaceRgb: '52 63 68',
  surfaceMuted: '#3a454a',     // 第三层：bg2 (even lighter)
  surfaceMutedRgb: '58 69 74',
  surfaceRaised: '#445055',    // 第四层：bg3 (浮起元素)
  surfaceRaisedRgb: '68 80 85',
  surfaceOverlay: '#4f5b58',   // 第五层：bg5 (最高层)
  surfaceOverlayRgb: '79 91 88',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#d3c6aa',              // 主要文字：fg
  inkRgb: '211 198 170',
  inkSoft: '#c5b89d',          // 次要文字：稍暗的 fg
  inkSoftRgb: '197 184 157',
  inkMuted: '#859289',         // 提示文字：grey1
  inkMutedRgb: '133 146 137',
  inkDisabled: '#7a8478',      // 禁用文字：grey0
  inkDisabledRgb: '122 132 120',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#4f585e',           // 一般边框：bg5
  borderRgb: '79 88 94',
  borderSubtle: '#343f44',     // 细分隔线：bg1
  borderSubtleRgb: '52 63 68',
  borderStrong: '#596763',     // 强调边框：bg5 variant
  borderStrongRgb: '89 103 99',
  borderFocus: '#a7c080',      // Focus 边框：green
  borderFocusRgb: '167 192 128',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#2b3339',          // 侧边栏背景：bg_dim
  sidebarRgb: '43 51 57',
  sidebarSurface: '#343f44',   // 侧边栏内区域：bg1
  sidebarSurfaceRgb: '52 63 68',
  sidebarText: '#d3c6aa',      // 侧边栏文字：fg
  sidebarTextRgb: '211 198 170',
  sidebarItemHover: '#3a454a', // 导航项 hover：bg2
  sidebarItemHoverRgb: '58 69 74',
  sidebarItemActive: '#445055', // 导航项 active：bg3
  sidebarItemActiveRgb: '68 80 85',

  // ============================================
  // Accent（品牌色 - Everforest 用绿色作为主色）
  // ============================================
  accent: '#a7c080',           // 主色：green
  accentRgb: '167 192 128',
  accentHover: '#8da16b',      // hover：稍暗的 green
  accentHoverRgb: '141 161 107',
  accentActive: '#788a5a',     // active：更暗
  accentActiveRgb: '120 138 90',
  accentSoft: '#3a454a',       // 柔和背景：bg2
  accentSoftRgb: '58 69 74',
  accentSoftHover: '#445055',  // 柔和背景 hover：bg3
  accentSoftHoverRgb: '68 80 85',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Everforest green (同 accent) */
  success: '#a7c080',
  successRgb: '167 192 128',
  successSoft: '#343f44',      // 用 bg1 作为背景
  successSoftRgb: '52 63 68',
  successBorder: '#83c092',    // aqua (border)
  successBorderRgb: '131 192 146',
  
  /** 错误：Everforest red */
  error: '#e67e80',
  errorRgb: '230 126 128',
  errorSoft: '#343f44',
  errorSoftRgb: '52 63 68',
  errorBorder: '#f85552',      // bright red
  errorBorderRgb: '248 85 82',
  
  /** 运行中：Everforest yellow */
  running: '#dbbc7f',
  runningRgb: '219 188 127',
  runningSoft: '#343f44',
  runningSoftRgb: '52 63 68',
  runningBorder: '#ea9871',    // orange
  runningBorderRgb: '234 152 113',
  
  /** 警告：Everforest orange */
  warning: '#e69875',
  warningRgb: '230 152 117',
  warningSoft: '#343f44',
  warningSoftRgb: '52 63 68',
  warningBorder: '#dbbc7f',    // yellow (border)
  warningBorderRgb: '219 188 127',
  
  /** 等待中：用 Everforest 的 purple */
  pending: '#d699b6',
  pendingRgb: '214 153 182',
  pendingSoft: '#343f44',
  pendingSoftRgb: '52 63 68',
  
  /** 排队中：用类似的 aqua */
  queued: '#7fbbb3',
  queuedRgb: '127 187 179',
  queuedSoft: '#343f44',
  queuedSoftRgb: '52 63 68',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#a7c080',
  buttonPrimaryRgb: '167 192 128',
  buttonPrimaryHover: '#8da16b',
  buttonPrimaryHoverRgb: '141 161 107',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#343f44',
  buttonSecondaryRgb: '52 63 68',
  buttonSecondaryHover: '#3a454a',
  buttonSecondaryHoverRgb: '58 69 74',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#343f44',
  buttonGhostHoverRgb: '52 63 68',
  
  /** 卡片 */
  cardBg: '#343f44',
  cardBgRgb: '52 63 68',
  cardBorder: '#4f585e',
  cardBorderRgb: '79 88 94',
  cardHover: '#3a454a',
  cardHoverRgb: '58 69 74',
  
  /** 输入框 */
  inputBg: '#2d353b',
  inputBgRgb: '45 53 59',
  inputBorder: '#4f585e',
  inputBorderRgb: '79 88 94',
  inputFocus: '#a7c080',
  inputFocusRgb: '167 192 128',
  inputPlaceholder: '#859289',
  inputPlaceholderRgb: '133 146 137',
  
  /** 表格 */
  tableHeaderBg: '#343f44',
  tableHeaderBgRgb: '52 63 68',
  tableRowHover: '#3a454a',
  tableRowHoverRgb: '58 69 74',
  tableRowSelected: '#445055',
  tableRowSelectedRgb: '68 80 85',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#4f585e',
  badgeNeutralBgRgb: '79 88 94',
  badgeNeutralText: '#d3c6aa',
  badgeNeutralTextRgb: '211 198 170',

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
  info: '#7fbbb3',             // Everforest aqua
  infoRgb: '127 187 179',
  infoSoft: '#343f44',
  infoSoftRgb: '52 63 68',
  
  neutral: '#859289',          // grey1
  neutralRgb: '133 146 137',
  
  mutedPurple: '#d699b6',      // Everforest purple
  mutedPurpleRgb: '214 153 182',
};
