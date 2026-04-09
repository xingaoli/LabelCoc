# LabelCoc 项目规范

本文件定义 LabelCoc 项目的文件组织规范，确保 AI 助手（Claude）和开发者保持一致。

## 📁 目录结构
目录结构请参考STRUCTURE.md

## 设计原则

### 1. 分层架构
- UI层不包含业务逻辑
- Core层不包含UI代码
- 通过信号/槽通信

### 2. 单一职责
- 每个模块只做一件事
- 避免循环依赖

### 3. 可测试性
- 业务逻辑与UI分离
- 便于单元测试

### 4. 可扩展性
- 使用接口抽象
- 便于添加新功能


## 📝 重要文档组织规则，再次强调

### 根目录文档（仅保留核心文档）
- **README.md** - 项目概述，必须保持更新为最新版
- **DEVELOPMENT.md** - 开发日志，倒序排列，每次重要变更都需添加
- **CLAUDE.md** - 本文档
- **STRUCTURE.md** - 项目目录结构
- **TODO.md** - 待办事项

### docs/ 目录文档

- 一些其它有助于理解项目的文档
- 完成功能时需要创建的临时文档
- 问题排查记录等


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


## 🗑️ 临时文件处理

### 禁止创建在根目录的临时文件
- ❌ ~~`ERROR_REPORT.md`~~ → 用 `docs/archive/error_report_YYYYMMDD.md`
- ❌ ~~`PROJECT_STATUS.md`~~ → 用 `docs/status_YYYYMMDD.md` 或直接删除
- ❌ ~~`FEATURE_PLAN.md`~~ → 用 `docs/features/feature_name.md`

### 临时文档存放位置
```bash
# 临时笔记（开发过程中的想法）
docs/idea_YYYYMMDD.md

# 归档文档（已完成但保留参考）
docs/archive/old_feature_implementation.md
docs/archive/error_report_fixed_YYYYMMDD.md
```
