/**
 * Gruvbox Dark Theme - Complete Color System
 * 
 * 基于 Gruvbox 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://github.com/morhetz/gruvbox
 */

import type { ThemeConfig } from '../themes-new';

export const gruvboxDark: ThemeConfig = {
  name: 'gruvbox-dark',
  description: 'Gruvbox dark with gray background, warm and colorful but not too bright',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#282828',           // 最底层：hard dark
  canvasRgb: '40 40 40',
  surface: '#3c3836',          // 第二层：dark0 (soft)
  surfaceRgb: '60 56 54',
  surfaceMuted: '#32302f',     // 第三层：dark0_hard
  surfaceMutedRgb: '50 48 47',
  surfaceRaised: '#504945',    // 第四层：dark1 (浮起元素)
  surfaceRaisedRgb: '80 73 69',
  surfaceOverlay: '#665c54',   // 第五层：dark2 (最高层)
  surfaceOverlayRgb: '102 92 84',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#ebdbb2',              // 主要文字：light4
  inkRgb: '235 219 178',
  inkSoft: '#d5c4a1',          // 次要文字：light3
  inkSoftRgb: '213 196 161',
  inkMuted: '#a89984',         // 提示文字：light2
  inkMutedRgb: '168 153 132',
  inkDisabled: '#7c6f64',      // 禁用文字：light1
  inkDisabledRgb: '124 111 100',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#504945',           // 一般边框：dark1
  borderRgb: '80 73 69',
  borderSubtle: '#3c3836',     // 细分隔线：dark0
  borderSubtleRgb: '60 56 54',
  borderStrong: '#665c54',     // 强调边框：dark2
  borderStrongRgb: '102 92 84',
  borderFocus: '#83a598',      // Focus 边框：blue (gruvbox blue)
  borderFocusRgb: '131 165 152',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#1d2021',          // 侧边栏背景：dark hard
  sidebarRgb: '29 32 33',
  sidebarSurface: '#3c3836',   // 侧边栏内区域：dark0
  sidebarSurfaceRgb: '60 56 54',
  sidebarText: '#ebdbb2',      // 侧边栏文字：light4
  sidebarTextRgb: '235 219 178',
  sidebarItemHover: '#3c3836', // 导航项 hover：dark0
  sidebarItemHoverRgb: '60 56 54',
  sidebarItemActive: '#504945', // 导航项 active：dark1
  sidebarItemActiveRgb: '80 73 69',

  // ============================================
  // Accent（品牌色 - Gruvbox 用橙色作为主色）
  // ============================================
  accent: '#ebdbb2',           // 主色：light4 (米色/cream) - 舒服不刺眼
  accentRgb: '235 219 178',
  accentHover: '#d65d0e',      // hover：darker orange
  accentHoverRgb: '214 93 14',
  accentActive: '#b85c0a',     // active：even darker
  accentActiveRgb: '184 92 10',
  accentSoft: '#504945',       // 柔和背景：dark1
  accentSoftRgb: '80 73 69',
  accentSoftHover: '#665c54',  // 柔和背景 hover：dark2
  accentSoftHoverRgb: '102 92 84',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Gruvbox bright_green */
  success: '#b8bb26',
  successRgb: '184 187 38',
  successSoft: '#3c3836',      // 用 dark0 作为背景
  successSoftRgb: '60 56 54',
  successBorder: '#98971a',    // neutral_green (border)
  successBorderRgb: '152 151 26',
  
  /** 错误：Gruvbox bright_red */
  error: '#fb4934',
  errorRgb: '251 73 52',
  errorSoft: '#3c3836',
  errorSoftRgb: '60 56 54',
  errorBorder: '#cc241d',      // neutral_red
  errorBorderRgb: '204 36 29',
  
  /** 运行中：Gruvbox bright_blue */
  running: '#83a598',
  runningRgb: '131 165 152',
  runningSoft: '#3c3836',
  runningSoftRgb: '60 56 54',
  runningBorder: '#458588',    // neutral_blue
  runningBorderRgb: '69 133 136',
  
  /** 警告：Gruvbox bright_yellow */
  warning: '#fabd2f',
  warningRgb: '250 189 47',
  warningSoft: '#3c3836',
  warningSoftRgb: '60 56 54',
  warningBorder: '#d79921',    // neutral_yellow
  warningBorderRgb: '215 153 33',
  
  /** 等待中：用 Gruvbox 的 gray */
  pending: '#a89984',
  pendingRgb: '168 153 132',
  pendingSoft: '#3c3836',
  pendingSoftRgb: '60 56 54',
  
  /** 排队中：用类似的 gray */
  queued: '#928374',
  queuedRgb: '146 131 116',
  queuedSoft: '#3c3836',
  queuedSoftRgb: '60 56 54',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#fe8019',
  buttonPrimaryRgb: '254 128 25',
  buttonPrimaryHover: '#d65d0e',
  buttonPrimaryHoverRgb: '214 93 14',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#3c3836',
  buttonSecondaryRgb: '60 56 54',
  buttonSecondaryHover: '#504945',
  buttonSecondaryHoverRgb: '80 73 69',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#3c3836',
  buttonGhostHoverRgb: '60 56 54',
  
  /** 卡片 */
  cardBg: '#3c3836',
  cardBgRgb: '60 56 54',
  cardBorder: '#504945',
  cardBorderRgb: '80 73 69',
  cardHover: '#504945',
  cardHoverRgb: '80 73 69',
  
  /** 输入框 */
  inputBg: '#32302f',
  inputBgRgb: '50 48 47',
  inputBorder: '#504945',
  inputBorderRgb: '80 73 69',
  inputFocus: '#83a598',
  inputFocusRgb: '131 165 152',
  inputPlaceholder: '#7c6f64',
  inputPlaceholderRgb: '124 111 100',
  
  /** 表格 */
  tableHeaderBg: '#3c3836',
  tableHeaderBgRgb: '60 56 54',
  tableRowHover: '#32302f',
  tableRowHoverRgb: '50 48 47',
  tableRowSelected: '#504945',
  tableRowSelectedRgb: '80 73 69',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#504945',
  badgeNeutralBgRgb: '80 73 69',
  badgeNeutralText: '#ebdbb2',
  badgeNeutralTextRgb: '235 219 178',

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
  info: '#83a598',             // Gruvbox blue
  infoRgb: '131 165 152',
  infoSoft: '#3c3836',
  infoSoftRgb: '60 56 54',
  
  neutral: '#a89984',          // light2
  neutralRgb: '168 153 132',
  
  mutedPurple: '#d3869b',      // Gruvbox bright purple (for special highlights)
  mutedPurpleRgb: '211 134 155',
};
