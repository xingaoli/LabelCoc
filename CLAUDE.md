# LabelCoc 项目规范

本文件定义 LabelCoc 项目的文件组织规范，确保 AI 助手（Claude）和开发者保持一致。

## 📁 目录结构
整体录结构和设计原则请参考docs/PROJECT_STRUCTURE.md

## 📝 重要文档组织规则，再次强调

### 根目录文档（仅保留核心文档）
- **README.md** - 项目概述，必须保持更新为最新版
- **DEVELOPMENT.md** - 开发日志，倒序排列，每次重要变更都需添加
- **CLAUDE.md** - 本文档
- **TODO.md** - 待办事项

### docs/ 目录文档

**docs/features/** - 功能特性文档
- 当实现一个重大功能时可以发布一个文档，详细描述这个功能
- 文件命名：`feature_name.md`
- 包含：概述、用法、技术细节、状态
- **示例**：`docs/features/trajectory_projection.md`

**docs/archive/** - 归档文档
- 完成功能时需要创建的临时文档
- 旧版本的实现文档
- 问题排查记录等
- **用途**：保留参考价值，但不再活跃维护


## 🧪 测试文件规范

### 位置
**必须**放在 `tests/` 目录

### 命名规范
- `test_*.py` - 单元测试
- `test_*.py` - 集成测试

### 示例
- ✅ `tests/test_data_loading.py`
- ✅ `tests/test_trajectory_projection.py`
- ❌ ~~`test_data_loading.py`~~（根目录）

## 🎨 示例代码规范

### 位置
**必须**放在 `examples/` 目录

### 命名规范
- `demo_*.py` - 功能演示脚本
- `example_*.py` - 使用示例

### 示例
- ✅ `examples/demo_trajectory_projection.py`
- ❌ ~~`demo_trajectory_projection.py`~~（根目录）

## 🗑️ 临时文件处理

### 禁止创建在根目录的临时文件
- ❌ ~~`ERROR_REPORT.md`~~ → 用 `docs/archive/error_report_YYYYMMDD.md`
- ❌ ~~`PROJECT_STATUS.md`~~ → 用 `docs/status_YYYYMMDD.md` 或直接删除
- ❌ ~~`FEATURE_PLAN.md`~~ → 用 `docs/features/feature_name.md`

### 临时文档存放位置
```bash
# 临时笔记（开发过程中的想法）
notebooks/idea_YYYYMMDD.md

# 归档文档（已完成但保留参考）
docs/archive/old_feature_implementation.md
docs/archive/error_report_fixed_YYYYMMDD.md
```
