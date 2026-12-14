/**
 * Gruvbox Light Theme - Complete Color System
 * 
 * 基于 Gruvbox Light 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/morhetz/gruvbox
 */

import type { ThemeConfig } from '../themes-new';

export const gruvboxLight: ThemeConfig = {
  name: 'gruvbox-light',
  description: 'Gruvbox light with cream background, warm and comfortable colors',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#f9f5d7',           // 最底层：light0 (cream/白底)
  canvasRgb: '249 245 215',
  surface: '#fbf1c7',          // 第二层：light1
  surfaceRgb: '251 241 199',
  surfaceMuted: '#f2e5bc',     // 第三层：light2
  surfaceMutedRgb: '242 229 188',
  surfaceRaised: '#ebdbb2',    // 第四层：light3 (浮起元素)
  surfaceRaisedRgb: '235 219 178',
  surfaceOverlay: '#d5c4a1',   // 第五层：light4 (最高层)
  surfaceOverlayRgb: '213 196 161',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#282828',              // 主要文字：dark0 (深灰/黑)
  inkRgb: '40 40 40',
  inkSoft: '#3c3836',          // 次要文字：dark1
  inkSoftRgb: '60 56 54',
  inkMuted: '#7c6f64',         // 提示文字：dark4
  inkMutedRgb: '124 111 100',
  inkDisabled: '#a89984',      // 禁用文字：dark3 (更淡)
  inkDisabledRgb: '168 153 132',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#d5c4a1',           // 一般边框：light4
  borderRgb: '213 196 161',
  borderSubtle: '#ebdbb2',     // 细分隔线：light3
  borderSubtleRgb: '235 219 178',
  borderStrong: '#a89984',     // 强调边框：dark3
  borderStrongRgb: '168 153 132',
  borderFocus: '#458588',      // Focus 边框：blue (neutral)
  borderFocusRgb: '69 133 136',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#ebdbb2',          // 侧边栏背景：light3 (米色)
  sidebarRgb: '235 219 178',
  sidebarSurface: '#f2e5bc',   // 侧边栏内区域：light2
  sidebarSurfaceRgb: '242 229 188',
  sidebarText: '#282828',      // 侧边栏文字：dark0
  sidebarTextRgb: '40 40 40',
  sidebarItemHover: '#d5c4a1', // 导航项 hover：light4
  sidebarItemHoverRgb: '213 196 161',
  sidebarItemActive: '#b8bb26', // 导航项 active：green (neutral)
  sidebarItemActiveRgb: '184 187 38',

  // ============================================
  // Accent（品牌色 - Gruvbox Light 用绿色作为主色）
  // ============================================
  accent: '#689d6a',           // 主色：neutral_green (舒服的茶色)
  accentRgb: '104 157 106',
  accentHover: '#557e55',      // hover：更深的 green
  accentHoverRgb: '85 126 85',
  accentActive: '#456345',     // active：最深
  accentActiveRgb: '69 99 69',
  accentSoft: '#f2e5bc',       // 柔和背景：light2
  accentSoftRgb: '242 229 188',
  accentSoftHover: '#ebdbb2',  // 柔和背景 hover：light3
  accentSoftHoverRgb: '235 219 178',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Gruvbox Light green */
  success: '#98971a',
  successRgb: '152 151 26',
  successSoft: '#fbf1c7',      // 用 light1 作为背景
  successSoftRgb: '251 241 199',
  successBorder: '#689d6a',    // neutral_green
  successBorderRgb: '104 157 106',
  
  /** 错误：Gruvbox Light red */
  error: '#cc241d',
  errorRgb: '204 36 29',
  errorSoft: '#fbf1c7',
  errorSoftRgb: '251 241 199',
  errorBorder: '#9d0006',      // neutral_red (dark)
  errorBorderRgb: '157 0 6',
  
  /** 运行中：Gruvbox Light blue */
  running: '#458588',
  runningRgb: '69 133 136',
  runningSoft: '#fbf1c7',
  runningSoftRgb: '251 241 199',
  runningBorder: '#076678',    // neutral_blue (dark)
  runningBorderRgb: '7 102 120',
  
  /** 警告：Gruvbox Light yellow/orange */
  warning: '#d79921',
  warningRgb: '215 153 33',
  warningSoft: '#fbf1c7',
  warningSoftRgb: '251 241 199',
  warningBorder: '#b57614',    // neutral_yellow (dark)
  warningBorderRgb: '181 118 20',
  
  /** 等待中：用 Gruvbox 的 purple */
  pending: '#b16286',
  pendingRgb: '177 98 134',
  pendingSoft: '#fbf1c7',
  pendingSoftRgb: '251 241 199',
  
  /** 排队中：用类似的 aqua */
  queued: '#689d6a',
  queuedRgb: '104 157 106',
  queuedSoft: '#fbf1c7',
  queuedSoftRgb: '251 241 199',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#689d6a',
  buttonPrimaryRgb: '104 157 106',
  buttonPrimaryHover: '#557e55',
  buttonPrimaryHoverRgb: '85 126 85',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#fbf1c7',
  buttonSecondaryRgb: '251 241 199',
  buttonSecondaryHover: '#f2e5bc',
  buttonSecondaryHoverRgb: '242 229 188',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#fbf1c7',
  buttonGhostHoverRgb: '251 241 199',
  
  /** 卡片 */
  cardBg: '#fbf1c7',
  cardBgRgb: '251 241 199',
  cardBorder: '#d5c4a1',
  cardBorderRgb: '213 196 161',
  cardHover: '#f2e5bc',
  cardHoverRgb: '242 229 188',
  
  /** 输入框 */
  inputBg: '#f9f5d7',
  inputBgRgb: '249 245 215',
  inputBorder: '#d5c4a1',
  inputBorderRgb: '213 196 161',
  inputFocus: '#458588',
  inputFocusRgb: '69 133 136',
  inputPlaceholder: '#7c6f64',
  inputPlaceholderRgb: '124 111 100',
  
  /** 表格 */
  tableHeaderBg: '#fbf1c7',
  tableHeaderBgRgb: '251 241 199',
  tableRowHover: '#f2e5bc',
  tableRowHoverRgb: '242 229 188',
  tableRowSelected: '#ebdbb2',
  tableRowSelectedRgb: '235 219 178',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#d5c4a1',
  badgeNeutralBgRgb: '213 196 161',
  badgeNeutralText: '#282828',
  badgeNeutralTextRgb: '40 40 40',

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
  info: '#458588',             // Gruvbox blue
  infoRgb: '69 133 136',
  infoSoft: '#fbf1c7',
  infoSoftRgb: '251 241 199',
  
  neutral: '#7c6f64',          // dark4
  neutralRgb: '124 111 100',
  
  mutedPurple: '#b16286',      // Gruvbox purple
  mutedPurpleRgb: '177 98 134',
};
