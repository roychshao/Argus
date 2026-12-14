/**
 * Nord Theme - Complete Color System
 * 
 * 基于 Nord 原始配色方案，扩展为完整的 134 字段系统
 * 参考：https://www.nordtheme.com/
 */

import type { ThemeConfig } from '../themes-new';

export const nord: ThemeConfig = {
  name: 'nord',
  description: 'Arctic, north-bluish color palette optimized for readability and long-term use',

  // ============================================
  // Background Layers（背景层次）
  // ============================================
  canvas: '#2e3440',           // 最底层：nord0 (polar night)
  canvasRgb: '46 52 64',
  surface: '#3b4252',          // 第二层：nord1
  surfaceRgb: '59 66 82',
  surfaceMuted: '#434c5e',     // 第三层：nord2
  surfaceMutedRgb: '67 76 94',
  surfaceRaised: '#4c566a',    // 第四层：nord3 (浮起元素)
  surfaceRaisedRgb: '76 86 106',
  surfaceOverlay: '#5e81ac',   // 第五层：nord10 (最高层)
  surfaceOverlayRgb: '94 129 172',

  // ============================================
  // Text Hierarchy（文字层次）
  // ============================================
  ink: '#eceff4',              // 主要文字：nord6 (snow storm)
  inkRgb: '236 239 244',
  inkSoft: '#e5e9f0',          // 次要文字：nord5
  inkSoftRgb: '229 233 240',
  inkMuted: '#d8dee9',         // 提示文字：nord4
  inkMutedRgb: '216 222 233',
  inkDisabled: '#8fbcbb',      // 禁用文字：nord7 (frost)
  inkDisabledRgb: '143 188 187',

  // ============================================
  // Borders（边框）
  // ============================================
  border: '#4c566a',           // 一般边框：nord3
  borderRgb: '76 86 106',
  borderSubtle: '#3b4252',     // 细分隔线：nord1
  borderSubtleRgb: '59 66 82',
  borderStrong: '#5e81ac',     // 强调边框：nord10
  borderStrongRgb: '94 129 172',
  borderFocus: '#88c0d0',      // Focus 边框：nord8 (frost cyan)
  borderFocusRgb: '136 192 208',

  // ============================================
  // Sidebar（侧边栏）
  // ============================================
  sidebar: '#2e3440',          // 侧边栏背景：nord0
  sidebarRgb: '46 52 64',
  sidebarSurface: '#3b4252',   // 侧边栏内区域：nord1
  sidebarSurfaceRgb: '59 66 82',
  sidebarText: '#eceff4',      // 侧边栏文字：nord6
  sidebarTextRgb: '236 239 244',
  sidebarItemHover: '#434c5e', // 导航项 hover：nord2
  sidebarItemHoverRgb: '67 76 94',
  sidebarItemActive: '#88c0d0', // 导航项 active：nord8
  sidebarItemActiveRgb: '136 192 208',

  // ============================================
  // Accent（品牌色 - Nord 用蓝绿色作为主色）
  // ============================================
  accent: '#88c0d0',           // 主色：nord8 (frost cyan)
  accentRgb: '136 192 208',
  accentHover: '#81a1c1',      // hover：nord9 (blue)
  accentHoverRgb: '129 161 193',
  accentActive: '#5e81ac',     // active：nord10
  accentActiveRgb: '94 129 172',
  accentSoft: '#434c5e',       // 柔和背景：nord2
  accentSoftRgb: '67 76 94',
  accentSoftHover: '#4c566a',  // 柔和背景 hover：nord3
  accentSoftHoverRgb: '76 86 106',

  // ============================================
  // Status Colors（状态颜色 - 每个状态三件套）
  // ============================================
  
  /** 成功：Nord green (nord14) */
  success: '#a3be8c',
  successRgb: '163 190 140',
  successSoft: '#3b4252',      // 用 nord1 作为背景
  successSoftRgb: '59 66 82',
  successBorder: '#8fbcbb',    // nord7 (border)
  successBorderRgb: '143 188 187',
  
  /** 错误：Nord red (nord11) */
  error: '#bf616a',
  errorRgb: '191 97 106',
  errorSoft: '#3b4252',
  errorSoftRgb: '59 66 82',
  errorBorder: '#d08770',      // nord12 (orange-red border)
  errorBorderRgb: '208 135 112',
  
  /** 运行中：Nord yellow (nord13) */
  running: '#ebcb8b',
  runningRgb: '235 203 139',
  runningSoft: '#3b4252',
  runningSoftRgb: '59 66 82',
  runningBorder: '#d08770',    // nord12
  runningBorderRgb: '208 135 112',
  
  /** 警告：Nord orange (nord12) */
  warning: '#d08770',
  warningRgb: '208 135 112',
  warningSoft: '#3b4252',
  warningSoftRgb: '59 66 82',
  warningBorder: '#bf616a',    // nord11 (red border)
  warningBorderRgb: '191 97 106',
  
  /** 等待中：用 Nord 的 purple */
  pending: '#b48ead',
  pendingRgb: '180 142 173',
  pendingSoft: '#3b4252',
  pendingSoftRgb: '59 66 82',
  
  /** 排队中：用类似的 purple */
  queued: '#8fbcbb',
  queuedRgb: '143 188 187',
  queuedSoft: '#3b4252',
  queuedSoftRgb: '59 66 82',

  // ============================================
  // Component-Specific（组件特定颜色）
  // ============================================
  
  /** 主按钮：用 accent */
  buttonPrimary: '#88c0d0',
  buttonPrimaryRgb: '136 192 208',
  buttonPrimaryHover: '#81a1c1',
  buttonPrimaryHoverRgb: '129 161 193',
  
  /** 次要按钮：用 surface */
  buttonSecondary: '#3b4252',
  buttonSecondaryRgb: '59 66 82',
  buttonSecondaryHover: '#434c5e',
  buttonSecondaryHoverRgb: '67 76 94',
  
  /** Ghost 按钮：透明 */
  buttonGhost: 'transparent',
  buttonGhostRgb: '0 0 0',
  buttonGhostHover: '#3b4252',
  buttonGhostHoverRgb: '59 66 82',
  
  /** 卡片 */
  cardBg: '#3b4252',
  cardBgRgb: '59 66 82',
  cardBorder: '#4c566a',
  cardBorderRgb: '76 86 106',
  cardHover: '#434c5e',
  cardHoverRgb: '67 76 94',
  
  /** 输入框 */
  inputBg: '#2e3440',
  inputBgRgb: '46 52 64',
  inputBorder: '#4c566a',
  inputBorderRgb: '76 86 106',
  inputFocus: '#88c0d0',
  inputFocusRgb: '136 192 208',
  inputPlaceholder: '#d8dee9',
  inputPlaceholderRgb: '216 222 233',
  
  /** 表格 */
  tableHeaderBg: '#3b4252',
  tableHeaderBgRgb: '59 66 82',
  tableRowHover: '#434c5e',
  tableRowHoverRgb: '67 76 94',
  tableRowSelected: '#4c566a',
  tableRowSelectedRgb: '76 86 106',
  
  /** Badge/Chip 中性 */
  badgeNeutralBg: '#4c566a',
  badgeNeutralBgRgb: '76 86 106',
  badgeNeutralText: '#eceff4',
  badgeNeutralTextRgb: '236 239 244',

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
  info: '#8fbcbb',             // Nord7 frost
  infoRgb: '143 188 187',
  infoSoft: '#3b4252',
  infoSoftRgb: '59 66 82',
  
  neutral: '#4c566a',          // Nord3
  neutralRgb: '76 86 106',
  
  mutedPurple: '#b48ead',      // Nord15 purple
  mutedPurpleRgb: '180 142 173',
};
