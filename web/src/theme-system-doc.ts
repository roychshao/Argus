/**
 * Complete Theme Color System
 * 
 * 设计原则：
 * 1. 每个主题需要 ~150-200 个颜色值
 * 2. 每个颜色都有明确的用途
 * 3. 完整的层次系统（背景、文字、边框）
 * 4. 完整的状态颜色（每个状态三件套）
 * 5. 组件特定颜色
 * 6. 交互状态完整
 */

// 这个文件将包含所有主题的完整颜色定义
// 每个主题都需要实现完整的 ThemeConfig 接口

export const themeDocumentation = `
# 完整主题颜色系统

## 颜色分类和用途

### 1. 背景层次（5层）
- canvas: 页面最底层背景
- surface: 主要容器（cards, panels）
- surfaceMuted: 次要区域（disabled sections）
- surfaceRaised: 浮起元素（modals, dropdowns）
- surfaceOverlay: 最高层（tooltips, popovers）

### 2. 文字层次（4层）
- ink: 主要文字（标题、重要内容）
- inkSoft: 次要文字（描述、副标题）
- inkMuted: 提示文字（labels, placeholders）
- inkDisabled: 禁用状态文字

### 3. 边框层次（4层）
- border: 一般边框（卡片、容器）
- borderSubtle: 细分隔线（dividers）
- borderStrong: 强调边框（重要容器）
- borderFocus: Focus 边框（输入框）

### 4. 状态颜色（6个状态 × 3 = 18个颜色）
每个状态都有：
- primary: 状态主色
- soft: 状态背景
- border: 状态边框

状态：
- success（成功）
- error（错误）
- running（运行中）
- warning（警告）
- pending（等待中）
- queued（排队中）

### 5. 组件特定颜色
- 按钮：primary, secondary, ghost（各带 hover）
- 卡片：bg, border, hover
- 输入框：bg, border, focus, placeholder
- 表格：header, row hover, row selected
- Badge：neutral bg, neutral text

### 6. 阴影和覆盖层
- shadowSm, shadowMd, shadowLg（三级阴影）
- overlayBg, backdrop

## 每个主题的完整颜色数量
预计每个主题需要：150-200 个颜色值
`
