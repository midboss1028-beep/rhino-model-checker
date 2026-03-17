# 筛查模型 (Rhino Model Check)

> Rhino/Grasshopper 3D模型问题检测工具

## 作用

这是一个Rhino（犀牛3D软件）的Python脚本，用于检测和筛查3D模型中的几何问题。

## 产生背景

在日常工作中，经常需要统计模型的**体积**、**表面积**等数据。但如果模型中存在有问题的构件（如非流形、开口等），统计脚本往往无法顺利执行。

传统方式是**人工逐一排查**，效率很低。因此编写了此脚本，实现**自动化检测和分类**，大幅提升工作效率。

---

## 核心功能

### ✅ 自动检测问题
- **Non-manifold** - 非流形几何体
- **Open / Not solid** - 开口或非实体
- **Invalid** - 无效几何体（可选）

### ✅ 自动分类到问题图层
- 将有问题的模型移动到 **"问题模型"** 图层（红色）

### ✅ 修复后自动移回原图层（重点！）
修复问题后，**再次运行脚本**：
- 自动检测已修复的模型
- 自动移动回原始图层
- 自动删除空的问题图层

> **无需手动操作**：修复模型 → 再次运行 → 自动整理

---

## 使用方法

### 1. 在Rhino中运行
```python
EditPythonScript
# 然后打开并运行此脚本
```

### 2. 操作流程
1. 运行脚本
2. 选中需要检查的 Breps 或 Polysurfaces
3. 脚本自动检测并分类
4. 查看结果对话框

### 3. 修复后再次运行
```
修复模型 → 选中模型 → 运行脚本 → 自动移回原图层
```

---

## 工作流程图

```
┌─────────────────┐
│  选中模型       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  检测问题       │──── 有问题 ────→ 移动到"问题模型"图层
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  修复模型       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│  再次运行脚本   │────→│ 自动移回原图层  │
└─────────────────┘     │ 删除空问题图层  │
                        └─────────────────┘
```

---

## 图层说明

| 图层 | 颜色 | 说明 |
|------|------|------|
| 问题模型 | 红色 | 根图层，存放问题模型 |
| 问题模型::xxx | 浅红色 | 子图层，按原图层名分组 |

---

## 配置选项

```python
CHECK_ISVALID = False  # 是否检查IsValid（更严格）
```

---

## 依赖

- Rhino 6.0+
- rhinoscriptsyntax
- scriptcontext
- System.Drawing

---

---

# English Version

## Rhino Model Check

A Python script for Rhino 3D software to detect and screen geometric problems in 3D models.

## Background

In daily work, we often need to calculate model **volume**, **surface area**, and other data. However, if the model contains problematic objects (such as non-manifold, open surfaces, etc.), the calculation scripts often fail to execute properly.

This script was created to achieve **automated detection and classification**, significantly improving work efficiency.

---

## Core Features

### ✅ Auto-Detect Problems
- **Non-manifold** - Edges or faces not continuous
- **Open / Not solid** - Has open surfaces or not a solid
- **Invalid** - Invalid geometry (optional)

### ✅ Auto-Move to Problem Layer
- Move problematic models to **"问题模型"** (Problem Model) layer (red)

### ✅ Auto-Restore to Original Layer (Key Feature!)
After fixing the problems, **run the script again**:
- Automatically detects fixed models
- Automatically moves them back to original layers
- Automatically deletes empty problem layers

> **No manual work needed**: Fix models → Run again → Auto-organize

---

## How to Use

1. In Rhino, run: `EditPythonScript`
2. Open and run this script
3. Select Breps/Polysurfaces to check

### After Fixing:
```
Fix models → Select models → Run script → Auto-restore to original layers
```

---

## Workflow

```
┌─────────────────┐
│  Select Models  │
└────────┬────────┘
         ▼
┌─────────────────┐
│ Detect Issues   │──── Has Issues ──→ Move to Problem Layer
└────────┬────────┘
         ▼
┌─────────────────┐
│  Fix Models     │
└────────┬────────┘
         ▼
┌─────────────────┐     ┌─────────────────┐
│  Run Again      │────→│ Auto-Restore    │
└─────────────────┘     │ Delete Empty    │
                        └─────────────────┘
```

## Dependencies

- Rhino 6.0+
- rhinoscriptsyntax
- scriptcontext
- System.Drawing
