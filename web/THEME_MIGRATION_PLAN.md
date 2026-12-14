# Theme System Migration - Option B

## 決定
Roy 選擇 Option B：使用新的 themes-new.ts（134 個字段的完整接口），為所有 9 個主題重新實現完整的顏色配置。

## 新接口优势
- **134 個字段** vs 舊的 73 個
- 5 層背景（canvas → surface → surfaceMuted → surfaceRaised → surfaceOverlay）
- 4 層文字（ink → inkSoft → inkMuted → inkDisabled）
- 4 層邊框（border → borderSubtle → borderStrong → borderFocus）
- 完整的狀態顏色（每個狀態三件套：primary/soft/border）
- 組件特定顏色（按鈕、卡片、輸入框、表格、badge）
- 交互狀態完整（hover/active/focus）
- 陰影和覆蓋層

## 實施計劃

### 文件結構
```
web/src/
├── themes-new.ts           # 新接口定義 + applyTheme 函數
├── themes/
│   ├── gruvbox-dark.ts     # ✅ 已完成
│   ├── tokyo-night.ts      # 待完成
│   ├── nord.ts             # 待完成
│   ├── everforest.ts       # 待完成
│   ├── kanagawa.ts         # 待完成
│   ├── solarized-osaka.ts  # 待完成
│   ├── monokai-pro.ts      # 待完成
│   ├── dracula.ts          # 待完成
│   └── one-dark.ts         # 待完成
└── index.ts                # 导出所有主题
```

### 每个主题需要
- 134 個顏色字段（完整实现）
- 基于原始配方案（Gruvbox, Tokyo Night, Nord, etc.）
- 每个颜色都有明确的用途（参考 THEME_COLOR_GUIDE.md）

## 当前进度
- ✅ 创建新接口（themes-new.ts）
- ✅ 创建文档（THEME_COLOR_GUIDE.md, THEME_REDESIGN_SUMMARY.md）
- ✅ 完成第一个主题（gruvbox-dark.ts）
- ⏳ 还需完成 8 个主题

## 下一步
1. 完成剩余 8 个主题的颜色配置
2. 创建 index.ts 导出所有主题
3. 更新现有的 themes.ts 使用新系统
4. 测试所有主题的视觉效果
