# Theme System Redesign Summary

## 问题
Roy 指出：「一個theme用的顏色太少而且沒有考慮什麼顏色放哪裡適合」

## 解决方案

### 1. 完整的颜色层次系统

**背景层次（5层）**
- `canvas`: 最底层页面背景
- `surface`: 主要容器背景（cards, panels）
- `surfaceMuted`: 次要区域（disabled sections）
- `surfaceRaised`: 浮起元素（modals, dropdowns）
- `surfaceOverlay`: 最高层 overlay（tooltips）

**文字层次（4层）**
- `ink`: 主要文字（标题、重要内容）
- `inkSoft`: 次要文字（描述、副标题）
- `inkMuted`: 提示文字（labels, placeholders）
- `inkDisabled`: 禁用状态文字

**边框层次（4层）**
- `border`: 一般边框（卡片、容器）
- `borderSubtle`: 细分隔线（dividers）
- `borderStrong`: 强调边框（重要容器）
- `borderFocus`: Focus 边框（输入框）

### 2. 完整的状态颜色系统

每个状态都有三件套：
- **primary**: 状态主色（badge、icon、文字）
- **soft**: 状态背景（badge bg、alert bg）
- **border**: 状态边框（alert border、badge border）

状态包括：
- `success`: 成功、完成
- `error`: 错误、失败
- `running`: 运行中
- `warning`: 警告
- `pending`: 等待中
- `queued`: 排队中

### 3. 组件特定颜色

**按钮**
- `buttonPrimary` + hover/active 状态
- `buttonSecondary` + hover 状态
- `buttonGhost` + hover 状态

**卡片**
- `cardBg`, `cardBorder`, `cardHover`

**输入框**
- `inputBg`, `inputBorder`, `inputFocus`, `inputPlaceholder`

**表格**
- `tableHeaderBg`, `tableRowHover`, `tableRowSelected`

**Badge/Chip**
- `badgeNeutralBg`, `badgeNeutralText`

### 4. 交互状态完整

- 侧边栏：`sidebarItemHover`, `sidebarItemActive`
- Accent：`accentHover`, `accentActive`, `accentSoftHover`
- 所有状态颜色都有完整的交互状态

### 5. 阴影和覆盖层

- `shadowSm`, `shadowMd`, `shadowLg`: 三级阴影
- `overlayBg`, `backdrop`: 覆盖层和背景

## 使用原则

1. **层次分明**: 每个层次都要能看出来，从底到顶
2. **状态清晰**: 每个交互状态都有对应的颜色
3. **一致性**: 相同类型的元素使用相同的颜色模式
4. **可访问性**: 确保对比度足够（WCAG AA）
5. **主题切换**: 所有颜色通过 CSS variables

## 下一步

1. 为每个主题（gruvbox-dark, tokyo-night, nord, etc.）实现完整的颜色配置
2. 更新 CSS 使用这些新的颜色变量
3. 确保所有组件都使用正确的颜色
4. 测试所有主题的视觉效果
