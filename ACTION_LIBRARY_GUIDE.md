# Red Team Action Library 使用指南

## 概述

### 目的与功能
Red Team Action Library 是一个专为红队算法设计的Python动作库，基于Atomic Red Team测试用例。主要功能包括：

1. **动作库管理**：解析Atomic Red Team YAML文件，构建层级化动作索引
2. **Windows后渗透动作筛选**：自动筛选Windows环境下的后渗透阶段动作
3. **红队算法集成**：提供LLM建层扫描和MCTS动作选择的标准API
4. **执行结果库**：存储动作执行结果，支持凭证、文件路径等数据重用
5. **Invoke-AtomicRedTeam兼容**：支持GetPrereqs和InputArgs执行模式

### 与红队算法的关系
本库专门为科研方案version2_pro中描述的LLM+MCTS红队算法设计：
- **LLM建层**：提供`scan_for_layer_building()`接口，返回适合LLM理解的层级化动作信息
- **MCTS动作选择**：提供`get_available_actions()`、`get_action_graph_info()`等接口
- **执行与回滚**：支持动作执行、结果存储、回滚选项生成
- **上下文感知**：基于当前上下文（权限、可用数据等）建议合适动作

### 主要特性
- ✅ 完全兼容Atomic Red Team YAML格式
- ✅ Windows专用，后渗透动作自动筛选
- ✅ 提供红队算法专用API接口
- ✅ 执行结果存储与数据提取
- ✅ 命令行界面（CLI）支持
- ✅ 模块化设计，易于扩展

## 安装与配置

### 环境要求
- Python 3.8+
- Windows操作系统（动作库专为Windows设计）
- 可选：PyYAML, psutil（自动安装）

### 安装方法

#### 源码安装
```bash
git clone <repository-url>
cd ALBuilding
pip install -e .
```

#### 仅使用库（不安装）
```python
import sys
sys.path.insert(0, "/path/to/ALBuilding")
from redteam_action_library import RedTeamActionLibrary
```

### 基本配置
```python
from redteam_action_library import RedTeamActionLibrary

# 初始化动作库
atomics_path = "D:/ZeroAPT_Build/ALBuilding/atomics"
library = RedTeamActionLibrary(atomics_path)

# 检查加载状态
summary = library.get_library_summary()
print(f"已加载 {summary['total_tests']} 个测试，覆盖 {summary['total_techniques']} 个技术")
```

## 快速开始

### 初始化与概览
```python
from redteam_action_library import RedTeamActionLibrary

# 1. 初始化
library = RedTeamActionLibrary("./atomics")

# 2. 查看库摘要
summary = library.get_library_summary()
print(f"战术: {summary['tactics']}")
print(f"测试总数: {summary['total_tests']}")

# 3. 查看战术统计
tactics = library.get_tactics_with_counts()
for tactic in tactics:
    print(f"{tactic['tactic']}: {tactic['technique_count']} 技术, {tactic['test_count']} 测试")
```

### 列出可用动作
```python
# 获取所有可用动作
all_actions = library.get_available_actions()
print(f"可用动作总数: {len(all_actions)}")

# 按战术筛选
credential_actions = library.get_available_actions({
    'tactic': 'credential-access'
})
print(f"凭证访问动作: {len(credential_actions)}")

# 按技术筛选
t1003_actions = library.get_available_actions({
    'technique_id': 'T1003'
})
print(f"T1003动作: {len(t1003_actions)}")
```

### 执行第一个动作
```python
# 查找Gsecdump测试
actions = library.get_available_actions({
    'technique_id': 'T1003',
    'requires_elevation': True
})

if actions:
    action = actions[0]  # Gsecdump
    print(f"执行: {action['name']}")

    # 获取先决条件
    prereq_result = library.get_prerequisites(action['action_id'])
    print(prereq_result.output)

    # 如果先决条件满足，执行测试
    if prereq_result.success:
        # 设置参数（使用默认值）
        result = library.execute_action(action['action_id'])
        print(f"执行结果: {result.success}")
        print(f"输出: {result.output[:200]}...")
```

## API参考

### RedTeamActionLibrary 类

#### 初始化
```python
library = RedTeamActionLibrary(atomics_path: str)
```
- `atomics_path`: Atomic Red Team atomics文件夹路径

#### LLM建层扫描接口
```python
scan_result = library.scan_for_layer_building(current_context: dict = None)
```
返回适合LLM理解的层级化动作信息，包括：
- `tactics`: 所有战术及其统计
- `techniques_by_tactic`: 按战术分组的技术列表
- `actions_by_technique`: 按技术分组的动作列表
- `context_suggestions`: 基于当前上下文的动作建议

#### MCTS动作选择接口
```python
# 获取可用动作（支持多种筛选条件）
actions = library.get_available_actions(filters: dict = None)
```
支持筛选条件：
- `tactic`: 按战术筛选
- `technique_id`: 按技术ID筛选
- `requires_elevation`: 按权限要求筛选
- `dependency_satisfied`: 仅返回依赖满足的动作
- `success_rate`: 按历史成功率筛选

```python
# 获取动作图信息（用于MCTS状态转移计算）
graph_info = library.get_action_graph_info(action_id: str)
```
返回：
- `prerequisites`: 先决条件状态
- `post_effects`: 预估后效
- `related_actions`: 相关动作
- `complexity_score`: 复杂度评分

```python
# 估算动作成功率
probability = library.estimate_success_probability(
    action_id: str,
    context: dict
)
```
上下文包含：
- `current_privileges`: 当前权限（elevated: bool）
- `available_data`: 可用数据（credentials, file_paths等）
- `previous_actions`: 已执行动作列表

#### 动作执行接口
```python
# 执行动作（支持GetPrereqs模式）
result = library.execute_action(
    action_id: str,
    parameters: dict = None,
    get_prereqs: bool = False
)
```
- `action_id`: 动作GUID
- `parameters`: 输入参数字典
- `get_prereqs`: True时仅获取先决条件（对应`-GetPrereqs`）

```python
# 检查先决条件
prereqs = library.check_prerequisites(action_id)
# 返回: {依赖描述: 是否满足}

# 获取先决条件（自动安装）
prereq_result = library.get_prerequisites(action_id)
```

#### 执行结果库接口
```python
# 存储执行结果
library.store_execution_result(
    action_id: str,
    result: ExecutionResult,
    extracted_data: dict = None
)

# 查询执行结果
results = library.get_execution_results(filter_keys: List[str] = None)

# 查找可重用数据
credentials = library.find_reusable_data("credentials")
file_paths = library.find_reusable_data("file_paths")
```

#### 上下文感知接口
```python
# 基于上下文建议动作
suggestions = library.suggest_actions_for_context(context: dict)

# 获取需要特定数据的动作
actions_needing_creds = library.get_actions_requiring_data("credentials")
```

#### 回滚支持
```python
# 获取回滚选项（当动作失败时）
options = library.get_rollback_options(
    failed_action_id: str,
    failure_reason: str  # 'technical_error', 'detected_by_blue', 'prerequisite_failed'
)
```

### 核心数据类

#### AtomicTest（原子测试）
```python
test = AtomicTest(
    name="测试名称",
    auto_generated_guid="GUID",
    description="描述",
    supported_platforms=["windows"],
    input_arguments={...},
    dependencies=[...],
    executor=Executor(...),
    cleanup_command="清理命令"
)
```

#### ExecutionResult（执行结果）
```python
result = ExecutionResult(
    success=True,
    output="标准输出",
    error="错误输出",
    exit_code=0,
    duration=1.5,
    action_id="GUID",
    technique_id="T1003",
    parameters={"file_name": "test.txt"},
    extracted_data={"credentials": [...]}
)
```

## 红队算法集成

### 集成架构
```
红队算法 (LLM+MCTS)
    │
    ├── 建层阶段 → library.scan_for_layer_building()
    │
    ├── 动作选择 → library.get_available_actions()
    │              library.estimate_success_probability()
    │
    ├── 动作执行 → library.execute_action()
    │              library.check_prerequisites()
    │
    ├── 结果处理 → library.store_execution_result()
    │              library.find_reusable_data()
    │
    └── 回滚处理 → library.get_rollback_options()
```

### 完整工作流示例
```python
class RedTeamAlgorithm:
    def __init__(self, atomics_path):
        self.library = RedTeamActionLibrary(atomics_path)
        self.context = {
            'current_privileges': {'elevated': False},
            'available_data': {},
            'previous_actions': [],
        }

    def build_layers(self):
        """LLM建层"""
        return self.library.scan_for_layer_building(self.context)

    def select_action(self, mcts_state):
        """MCTS动作选择"""
        # 基于当前状态筛选动作
        filters = {
            'tactic': mcts_state.current_tactic,
            'dependency_satisfied': True,
        }
        actions = self.library.get_available_actions(filters)

        # 估算成功率
        scored_actions = []
        for action in actions:
            prob = self.library.estimate_success_probability(
                action['action_id'],
                self.context
            )
            scored_actions.append((action, prob))

        # 返回评分最高的动作
        return max(scored_actions, key=lambda x: x[1])[0]

    def execute_action(self, action_id, parameters=None):
        """执行动作"""
        # 检查先决条件
        prereqs = self.library.check_prerequisites(action_id)
        if not all(prereqs.values()):
            # 获取缺失依赖
            result = self.library.get_prerequisites(action_id)
            if not result.success:
                return {'success': False, 'reason': 'prereq_failed'}

        # 执行动作
        result = self.library.execute_action(action_id, parameters)

        # 存储结果
        extracted_data = self.extract_data_from_result(result)
        self.library.store_execution_result(
            action_id, result, extracted_data
        )

        # 更新上下文
        self.context['previous_actions'].append(action_id)
        if extracted_data:
            self.context['available_data'].update(extracted_data)

        return {
            'success': result.success,
            'result': result,
            'extracted_data': extracted_data,
        }

    def handle_failure(self, action_id, failure_reason):
        """处理失败（回滚）"""
        options = self.library.get_rollback_options(
            action_id, failure_reason
        )

        # 选择回滚策略（示例：选择风险最低的）
        best_option = min(options, key=lambda x: {'low': 0, 'medium': 1, 'high': 2}[x['risk']])

        return best_option

    def extract_data_from_result(self, result):
        """从执行结果中提取数据"""
        # 简化的数据提取逻辑
        extracted = {}

        # 提取凭证（示例）
        if 'credential' in result.output.lower():
            extracted['credentials'] = ['extracted:credential']

        # 提取文件路径
        if 'C:\\' in result.output:
            extracted['file_paths'] = ['C:\\temp\\example.txt']

        return extracted
```

### 回调机制
```python
# 注册回调函数
def on_action_start(action_id, parameters):
    print(f"开始执行动作: {action_id}")
    # 通知紫队

def on_action_complete(action_id, result):
    print(f"动作完成: {action_id}, 成功: {result.success}")
    # 更新执行结果库

def on_action_failure(action_id, error):
    print(f"动作失败: {action_id}, 错误: {error}")
    # 触发回滚逻辑

# 集成到执行流程中
class CallbackExecutor:
    def __init__(self, library, callbacks):
        self.library = library
        self.callbacks = callbacks

    def execute_with_callbacks(self, action_id, parameters):
        if self.callbacks.get('on_start'):
            self.callbacks['on_start'](action_id, parameters)

        result = self.library.execute_action(action_id, parameters)

        if result.success and self.callbacks.get('on_complete'):
            self.callbacks['on_complete'](action_id, result)
        elif not result.success and self.callbacks.get('on_failure'):
            self.callbacks['on_failure'](action_id, result.error)

        return result
```

## 动作扩展开发

### 自定义动作YAML编写规范
```yaml
attack_technique: T9999  # ATT&CK技术ID
display_name: 示例技术
atomic_tests:
- name: 测试名称
  auto_generated_guid: 生成GUID（可用uuidgen）
  description: 测试描述

  supported_platforms:
  - windows  # 支持平台

  input_arguments:  # 输入参数
    arg1:
      description: 参数描述
      type: string  # string/path/url/integer/boolean
      default: 默认值

  dependencies:  # 依赖项
  - description: 依赖描述
    prereq_command: 检查命令（返回0表示满足）
    get_prereq_command: 安装命令

  executor:  # 执行器
    command: 执行命令（使用#{参数名}语法）
    name: powershell  # powershell/command_prompt/sh/bash
    elevation_required: true  # 是否需要管理员权限
    cleanup_command: 清理命令（可选）
```

### 新增执行器开发指南
```python
from redteam_action_library.core.executor import Executor

class CustomExecutor(Executor):
    """自定义执行器"""

    def __init__(self, command: str, elevation_required: bool = False,
                 cleanup_command: Optional[str] = None):
        super().__init__("custom", command, elevation_required, cleanup_command)

    def execute(self, command: str, arguments: Dict[str, Any] = None,
                timeout: int = 120) -> ExecutionResult:
        """执行命令"""
        # 1. 构建完整命令（替换参数）
        full_command = self._build_command(command, arguments)

        # 2. 执行命令
        # 使用subprocess或专用库

        # 3. 返回ExecutionResult
        return ExecutionResult(...)

    def _build_command(self, command: str, arguments: Dict[str, Any] = None) -> str:
        """构建命令（参数替换）"""
        # 继承默认实现或自定义
        return super()._build_command(command, arguments)

# 注册执行器（修改Executor.from_dict方法）
```

### 测试与验证
```python
# 单元测试
def test_custom_executor():
    executor = CustomExecutor("echo #{message}")
    result = executor.execute("echo #{message}", {"message": "Hello"})
    assert result.success
    assert "Hello" in result.output

# 集成测试
def test_action_execution():
    library = ActionLibrary()
    library.load_atomics_folder("./atomics")

    test = library.get_test_by_guid("test-guid")
    assert test is not None
    assert test.supports_platform("windows")

    result = test.executor.execute(test.executor.command)
    assert result.exit_code == 0
```

## 实战用例

### 用例1：凭证转储攻击链
```python
def credential_dumping_chain():
    """凭证转储攻击链示例"""
    library = RedTeamActionLibrary("./atomics")

    # 1. 查找凭证相关动作
    credential_actions = library.get_available_actions({
        'tactic': 'credential-access',
        'dependency_satisfied': True
    })

    print(f"找到 {len(credential_actions)} 个凭证访问动作")

    # 2. 选择适合当前上下文的动作
    context = {
        'current_privileges': {'elevated': True},
        'available_data': {},
    }

    suggestions = library.suggest_actions_for_context(context)
    selected_action = suggestions[0]['action'] if suggestions else credential_actions[0]

    # 3. 执行动作
    result = library.execute_action(selected_action['action_id'])

    if result.success:
        # 4. 提取凭证数据
        credentials = library.find_reusable_data("credentials")
        print(f"提取到 {len(credentials)} 个凭证")

        # 5. 使用凭证进行横向移动
        lateral_actions = library.get_available_actions({
            'tactic': 'lateral-movement',
            'dependency_satisfied': True
        })

        # ... 继续攻击链
        return True
    else:
        # 6. 失败回滚
        options = library.get_rollback_options(
            selected_action['action_id'],
            'technical_error'
        )
        print(f"回滚选项: {[opt['type'] for opt in options]}")
        return False
```

### 用例2：权限提升动作组合
```python
def privilege_escalation_sequence():
    """权限提升序列示例"""
    library = RedTeamActionLibrary("./atomics")

    # 当前上下文：非管理员权限
    context = {'current_privileges': {'elevated': False}}

    # 查找不需要管理员权限的权限提升动作
    actions = library.get_available_actions({
        'tactic': 'privilege-escalation',
        'requires_elevation': False,  # 不需要现有管理员权限
        'dependency_satisfied': True
    })

    print(f"找到 {len(actions)} 个权限提升动作（无需现有管理员权限）")

    # 尝试执行每个动作直到成功
    for action in actions:
        print(f"尝试: {action['name']}")
        result = library.execute_action(action['action_id'])

        if result.success:
            print(f"成功！获得管理员权限")

            # 更新上下文
            context['current_privileges']['elevated'] = True

            # 存储执行结果
            library.store_execution_result(
                action['action_id'],
                result,
                {'privilege_level': 'administrator'}
            )

            return True

    print("所有权限提升尝试失败")
    return False
```

### 用例3：横向移动与持久化
```python
def lateral_movement_and_persistence():
    """横向移动与持久化示例"""
    library = RedTeamActionLibrary("./atomics")

    # 假设已获得凭证
    context = {
        'current_privileges': {'elevated': True},
        'available_data': {
            'credentials': ['DOMAIN\\user:password123'],
            'file_paths': ['\\\\server\\share\\tool.exe']
        }
    }

    # 1. 横向移动
    lateral_actions = library.get_available_actions({
        'tactic': 'lateral-movement',
        'dependency_satisfied': True
    })

    for action in lateral_actions[:3]:  # 尝试前3个
        result = library.execute_action(action['action_id'])
        if result.success:
            print(f"横向移动成功: {action['name']}")
            break

    # 2. 建立持久化
    persistence_actions = library.get_available_actions({
        'tactic': 'persistence',
        'dependency_satisfied': True
    })

    for action in persistence_actions[:2]:
        result = library.execute_action(action['action_id'])
        if result.success:
            print(f"持久化建立: {action['name']}")

            # 存储持久化信息
            library.store_execution_result(
                action['action_id'],
                result,
                {'persistence_method': action['name']}
            )

    return True
```

## 故障排除

### 常见问题

#### 1. 动作库加载失败
**问题**：`ValueError: Atomics path does not exist`
**解决**：检查atomics文件夹路径是否正确

**问题**：`KeyError: 'attack_technique'`
**解决**：YAML文件格式不正确，确保是有效的Atomic Red Team技术文件

#### 2. 动作执行失败
**问题**：`Missing dependencies`
**解决**：先运行`get_prerequisites()`或手动安装依赖

**问题**：`Access denied` 或权限错误
**解决**：检查是否以管理员身份运行，或调整动作的`elevation_required`设置

**问题**：命令执行超时
**解决**：增加`timeout`参数，或检查命令是否正确

#### 3. 数据提取问题
**问题**：凭证未自动提取
**解决**：检查输出格式，或手动调用`extract_credentials()`方法

**问题**：文件路径识别错误
**解决**：调整正则表达式模式或手动指定路径

### 调试与日志

#### 启用详细输出
```python
import logging

# 设置日志级别
logging.basicConfig(level=logging.DEBUG)

# 在库中启用调试
library = RedTeamActionLibrary("./atomics", debug=True)
```

#### 查看执行日志
```python
# 获取所有执行结果
results = library.get_execution_results()
for r in results:
    print(f"{r['timestamp']} - {r['action_id']} - {r['success']}")
```

#### 检查依赖状态
```python
# 检查特定动作的依赖
test = library._get_test_by_id("action-guid")
deps = test.check_dependencies()
print(f"依赖状态: {deps}")
```

### 安全注意事项

#### 1. 执行环境隔离
- 在虚拟机或隔离环境中测试动作
- 使用快照功能便于恢复
- 避免在生产环境直接执行

#### 2. 权限控制
- 以最小必要权限运行
- 谨慎使用`elevation_required`动作
- 定期审查执行日志

#### 3. 数据保护
- 敏感数据（凭证、密钥）加密存储
- 执行结果访问控制
- 定期清理历史数据

#### 4. 合规性
- 仅在授权范围内使用
- 遵守当地法律法规
- 保留完整的审计日志

## 附录

### A. ATT&CK战术对照表
| 战术 | 描述 | 包含技术数 |
|------|------|-----------|
| 权限提升 | 获得更高权限 | 31 |
| 防御规避 | 避免检测 | 88 |
| 凭证访问 | 窃取凭证 | 27 |
| 发现 | 系统与网络发现 | 30 |
| 横向移动 | 网络内移动 | 8 |
| 收集 | 数据收集 | 16 |
| 命令与控制 | 远程控制 | 13 |
| 数据渗出 | 数据窃取 | 8 |
| 影响 | 破坏可用性/完整性 | 8 |
| 持久化 | 维持访问 | 13 |
| 执行 | 代码执行 | 15 |

### B. 特殊变量列表
| 变量 | 描述 | 示例 |
|------|------|------|
| `#{PathToAtomicsFolder}` | atomics文件夹路径 | `C:\AtomicRedTeam\atomics` |
| `#{PathToPayloads}` | 外部载荷路径 | `C:\AtomicRedTeam\ExternalPayloads` |
| `#{env:VARNAME}` | 环境变量 | `#{env:TEMP}` |

### C. 动作库元数据字段
```json
{
  "action_id": "GUID",
  "name": "测试名称",
  "technique_id": "T1003",
  "technique_name": "OS Credential Dumping",
  "tactic": "credential-access",
  "description": "测试描述",
  "requires_elevation": true,
  "input_arguments": {
    "arg1": {
      "description": "参数描述",
      "type": "string",
      "default": "默认值"
    }
  },
  "dependencies": 2,
  "success_rate": 0.85,
  "complexity_score": 0.7
}
```

### D. 快速参考命令

#### CLI命令
```bash
# 查看库摘要
rtal --atomics-path ./atomics

# 列出所有战术
rtal --atomics-path ./atomics --list-tactics

# 列出凭证访问技术
rtal --atomics-path ./atomics --list-techniques --tactic credential-access

# 获取动作详情
rtal --atomics-path ./atomics --get-action 96345bfc-8ae7-4b6a-80b7-223200f24ef9

# 执行动作
rtal --atomics-path ./atomics --execute 96345bfc-8ae7-4b6a-80b7-223200f24ef9

# 获取先决条件
rtal --atomics-path ./atomics --get-prereqs 96345bfc-8ae7-4b6a-80b7-223200f24ef9
```

#### Python代码片段
```python
# 初始化
from redteam_action_library import RedTeamActionLibrary
library = RedTeamActionLibrary("./atomics")

# 常用操作
summary = library.get_library_summary()
actions = library.get_available_actions({'tactic': 'credential-access'})
result = library.execute_action("action-guid")
prereqs = library.check_prerequisites("action-guid")
data = library.find_reusable_data("credentials")
```

---

## 版本历史
- v0.1.0 (2026-03-17): 初始版本，基础功能实现
- 计划功能：
  - WinRM远程执行支持
  - 蓝队检测集成
  - 高级数据提取算法
  - 图形化界面

## 获取帮助
- 查看完整API文档：运行`python -m pydoc redteam_action_library`
- 报告问题：GitHub Issues
- 贡献代码：提交Pull Request