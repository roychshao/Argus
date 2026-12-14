# Theme Color Placement Guide

## 每個顏色應該用在哪裡

### Background Layers（背景層次）
- **canvas**: 最底層背景（頁面主背景）
- **surface**: 卡片、面板的背景
- **surfaceMuted**: 次要区域、disabled 区域
- **surfaceRaised**: 浮起的元素（modals, dropdowns, popovers）
- **surfaceOverlay**: 最高层的 overlay（tooltips, context menus）

### Text Hierarchy（文字層次）
- **ink**: 主要文字（標題、重要內容）
- **inkSoft**: 次要文字（描述、副標題）
- **inkMuted**: 提示文字、placeholder、labels
- **inkDisabled**: 禁用状态的文字

### Borders（邊框）
- **border**: 一般邊框（卡片、容器）
- **borderSubtle**: 细分隔線、divider
- **borderStrong**: 強調邊框（重要容器、active 状态）
- **borderFocus**: 輸入框 focus 状态的邊框

### Sidebar（側邊欄）
- **sidebar**: 側邊欄背景
- **sidebarSurface**: 側邊欄内的卡片/区域
- **sidebarText**: 側邊欄文字
- **sidebarItemHover**: 導航項目 hover 背景
- **sidebarItemActive**: 導航項目 active/selected 背景

### Accent（品牌色）
- **accent**: 主按钮、links、active 状态
- **accentHover**: 主按钮 hover
- **accentActive**: 主按钮 clicked/pressed
- **accentSoft**: 次要按钮背景、选中状态的背景
- **accentSoftHover**: 次要按钮 hover

### Status Colors（状态颜色）
每个状态都有：
- **primary**: 状态主色（badge、icon）
- **soft**: 状态背景（badge bg、alert bg）
- **border**: 状态邊框（alert border、badge border）

状态包括：
- **success**: 成功、完成、绿色状态
- **error**: 错误、失败、红色状态
- **running**: 运行中、蓝色状态
- **warning**: 警告、黄色状态
- **pending**: 等待中、queued
- **queued**: 排队中

### Components（組件）

#### Buttons
- **buttonPrimary**: 主要按钮（CTA）
- **buttonSecondary**: 次要按钮
- **buttonGhost**: 透明按钮（ghost buttons）

#### Cards
- **cardBg**: 卡片背景
- **cardBorder**: 卡片边框
- **cardHover**: 卡片 hover 背景
- **cardShadow**: 卡片阴影

#### Inputs
- **inputBg**: 输入框背景
- **inputBorder**: 输入框边框
- **inputFocus**: 输入框 focus 边框
- **inputPlaceholder**: placeholder 文字颜色

#### Tables
- **tableHeaderBg**: 表格头部背景
- **tableRowHover**: 表格行 hover 背景
- **tableRowSelected**: 表格行选中背景
- **tableBorder**: 表格边框

#### Badges/Chips
- **badgeNeutralBg**: 中性 badge 背景
- **badgeNeutralText**: 中性 badge 文字

### Shadows & Overlays（阴影和覆盖层）
- **shadowSm**: 小阴影（subtle elevation）
- **shadowMd**: 中阴影（卡片、dropdowns）
- **shadowLg**: 大阴影（modals）
- **overlayBg**: overlay 背景
- **backdrop**: 全屏 backdrop（modal 背景）

## 使用原则

1. **层次分明**: 从 canvas → surface → surfaceRaised，每个层次都要能看出来
2. **状态清晰**: 每个交互状态（hover, active, focus, disabled）都要有对应的颜色
3. **一致性**: 相同类型的元素使用相同的颜色模式
4. **可访问性**: 确保文字和背景的对比度足够（WCAG AA 标准）
5. **主题切换**: 所有颜色都通过 CSS variables，切换主题时自动更新
