# 测试文档

## 目录结构

```
tests/
├── README.md                    # 本文件
├── __init__.py                  # 包初始化文件
├── 01_test_models.py            # 数据模型测试
├── 02_test_core_managers.py     # 核心管理器测试
├── 03_test_utils.py             # 工具函数测试
├── 04_test_widgets.py           # UI组件测试
├── 05_test_integration.py       # 集成测试
└── archive/                     # 历史测试归档
    ├── 2025-02-03_initial/      # 初始版本的测试
    │   ├── README.md            # 归档说明
    │   ├── test_basic.py
    │   ├── test_gui.py
    │   └── ...
    └── 2025-02-10_refactor/     # 重构后的测试（示例）
        └── README.md
```

## 当前测试

### 01_test_models.py
测试数据模型（Annotation, Video），无任何依赖。

### 02_test_core_managers.py
测试核心管理器（AnnotationManager, DatasetScanner, VideoManager）。

### 03_test_utils.py
测试工具函数（FTheta相机模型、轨迹投影、数据加载）。需要真实数据集。

### 04_test_widgets.py
测试UI组件。需要GUI环境。

### 05_test_integration.py
集成测试，验证所有组件协同工作。需要数据集和GUI环境。

## 运行测试

```bash
# 按顺序运行所有测试
uv run python tests/01_test_models.py
uv run python tests/02_test_core_managers.py
uv run python tests/03_test_utils.py
uv run python tests/04_test_widgets.py
uv run python tests/05_test_integration.py
```

详见项目根目录 [README.md](../README.md#测试)。

## 归档策略

当测试需要重大重构时，按以下步骤归档：

1. **创建新的归档目录**：`tests/archive/YYYY-MM-DD_description/`
2. **移动旧测试**：将当前测试移到归档目录
3. **编写归档说明**：在归档目录中创建 README.md，说明：
   - 归档日期
   - 归档原因（重构、功能变更等）
   - 这些测试的独特价值
4. **创建新测试**：在 `tests/` 根目录创建新的测试文件

## 归档示例

```bash
# 1. 创建归档目录
mkdir -p tests/archive/2025-02-10_refactor

# 2. 移动旧测试
mv tests/test_*.py tests/archive/2025-02-10_refactor/

# 3. 创建归档说明
cat > tests/archive/2025-02-10_refactor/README.md << 'EOF'
# 归档说明

## 归档日期
2025-02-10

## 归档原因
重构测试结构，采用渐进式测试方案。

## 独特价值
- `test_drawing_label.py` 包含详细的轨迹绘制测试
- `test_multi_camera.py` 包含多相机同步测试
- `test_data_loading.py` 包含数据加载的详细验证

这些测试场景在新测试中可能未完全覆盖，如有需要可参考。
EOF
```
