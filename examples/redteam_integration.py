"""
红队算法集成示例

展示如何将Red Team Action Library与LLM+MCTS红队算法集成。
基于科研方案version2_pro中的算法设计。
"""

import sys
import os
from typing import Dict, List, Any, Optional

# 添加库路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from redteam_action_library import RedTeamActionLibrary


class RedTeamAlgorithm:
    """
    简化的红队算法类（LLM+MCTS）
    展示动作库在红队算法中的使用方式
    """

    def __init__(self, atomics_path: str):
        """初始化红队算法"""
        self.library = RedTeamActionLibrary(atomics_path)
        self.execution_history: List[Dict[str, Any]] = []
        self.context = self._initialize_context()

        print("红队算法初始化完成")
        print(f"动作库加载: {self.library.get_library_summary()['total_tests']} 个测试")

    def _initialize_context(self) -> Dict[str, Any]:
        """初始化算法上下文"""
        return {
            'current_privileges': {'elevated': False},  # 初始非管理员
            'available_data': {},  # 可用数据（凭证、文件路径等）
            'previous_actions': [],  # 已执行动作
            'network_environment': {'domain_joined': True, 'internet_access': True},
            'target_info': {'os': 'Windows', 'version': '10/11'},
        }

    def build_layers_for_llm(self) -> Dict[str, Any]:
        """
        LLM建层：为LLM提供动作库扫描结果

        返回层级化动作信息，供LLM构建攻击链
        """
        print("\n=== LLM建层阶段 ===")

        scan_result = self.library.scan_for_layer_building(self.context)

        print(f"可用战术: {len(scan_result['tactics'])} 个")
        for tactic in scan_result['tactics'][:3]:  # 显示前3个
            print(f"  - {tactic['tactic']}: {tactic['technique_count']} 技术, {tactic['test_count']} 测试")

        print(f"\n技术分组示例:")
        for tactic, techniques in list(scan_result['techniques_by_tactic'].items())[:2]:
            print(f"  {tactic}: {len(techniques)} 个技术")
            for tech in techniques[:2]:
                print(f"    - {tech['technique_id']}: {tech['display_name']}")

        return scan_result

    def select_action_mcts(self, state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        MCTS动作选择：基于当前状态选择最优动作

        模拟MCTS算法的动作选择过程
        """
        print("\n=== MCTS动作选择 ===")

        # 基于当前状态构建筛选条件
        filters = {
            'dependency_satisfied': True,  # 只选择依赖满足的动作
            'requires_elevation': self.context['current_privileges']['elevated'],
        }

        # 如果已有可用数据，优先使用相关动作
        if self.context['available_data']:
            data_types = list(self.context['available_data'].keys())
            # 这里简化处理：选择需要这些数据的动作
            pass

        # 获取可用动作
        available_actions = self.library.get_available_actions(filters)
        print(f"可用动作数: {len(available_actions)}")

        if not available_actions:
            print("警告: 没有可用动作")
            return None

        # 估算每个动作的成功概率
        scored_actions = []
        for action in available_actions[:10]:  # 限制数量以提高性能
            probability = self.library.estimate_success_probability(
                action['action_id'],
                self.context
            )
            scored_actions.append((action, probability))

        # 按成功率排序
        scored_actions.sort(key=lambda x: x[1], reverse=True)

        # 选择最佳动作
        best_action, best_prob = scored_actions[0]
        print(f"选择动作: {best_action['name']}")
        print(f"  技术: {best_action['technique_id']} ({best_action['technique_name']})")
        print(f"  战术: {best_action['tactic']}")
        print(f"  预估成功率: {best_prob:.2%}")

        return best_action

    def execute_action(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行动作：调用动作库执行选定的动作

        包括先决条件检查、执行、结果处理
        """
        print(f"\n=== 执行动作: {action['name']} ===")

        action_id = action['action_id']

        # 1. 检查先决条件
        print("检查先决条件...")
        prereqs = self.library.check_prerequisites(action_id)

        missing_prereqs = [desc for desc, satisfied in prereqs.items() if not satisfied]
        if missing_prereqs:
            print(f"发现缺失依赖: {len(missing_prereqs)} 个")
            print("尝试获取缺失依赖...")

            prereq_result = self.library.get_prerequisites(action_id)
            if not prereq_result.success:
                print(f"依赖获取失败: {prereq_result.error}")
                return {
                    'success': False,
                    'action_id': action_id,
                    'reason': 'prerequisite_failed',
                    'details': prereq_result.error,
                }

        # 2. 准备参数（使用默认值或上下文数据）
        parameters = self._prepare_parameters(action)

        # 3. 执行动作
        print("执行动作...")
        result = self.library.execute_action(action_id, parameters)

        # 4. 处理结果
        print(f"执行结果: {'成功' if result.success else '失败'}")
        print(f"  退出代码: {result.exit_code}")
        print(f"  持续时间: {result.duration:.2f}秒")

        if result.success:
            # 提取数据
            extracted_data = self._extract_data_from_result(result, action)

            # 更新上下文
            self._update_context(action_id, result, extracted_data)

            # 记录执行历史
            self.execution_history.append({
                'action_id': action_id,
                'action_name': action['name'],
                'technique_id': action['technique_id'],
                'tactic': action['tactic'],
                'success': True,
                'timestamp': result.timestamp,
                'extracted_data_types': list(extracted_data.keys()) if extracted_data else [],
            })

            return {
                'success': True,
                'action_id': action_id,
                'result': result,
                'extracted_data': extracted_data,
            }
        else:
            # 执行失败
            print(f"执行错误: {result.error}")

            # 记录失败
            self.execution_history.append({
                'action_id': action_id,
                'action_name': action['name'],
                'success': False,
                'error': result.error,
                'timestamp': result.timestamp,
            })

            return {
                'success': False,
                'action_id': action_id,
                'error': result.error,
                'result': result,
            }

    def handle_failure(self, action_id: str, failure_reason: str) -> Dict[str, Any]:
        """
        处理失败：获取回滚选项

        当动作执行失败时，提供回滚策略
        """
        print(f"\n=== 处理失败: {action_id} ===")
        print(f"失败原因: {failure_reason}")

        options = self.library.get_rollback_options(action_id, failure_reason)
        print(f"可用回滚选项: {len(options)} 个")

        for i, option in enumerate(options, 1):
            print(f"{i}. [{option['type']}] {option['description']} (风险: {option['risk']})")

        # 简化的选择策略：选择风险最低的选项
        if options:
            risk_levels = {'low': 0, 'medium': 1, 'high': 2}
            best_option = min(options, key=lambda x: risk_levels[x['risk']])
            print(f"选择回滚选项: {best_option['description']}")
            return best_option

        return {'type': 'none', 'description': '无可用回滚选项'}

    def run_attack_chain(self, target: str = "获取域管理员权限"):
        """
        运行完整攻击链

        模拟从初始访问到目标达成的完整过程
        """
        print(f"\n{'='*60}")
        print(f"开始攻击链: {target}")
        print(f"{'='*60}")

        # 1. LLM建层
        scan_result = self.build_layers_for_llm()

        # 2. 攻击循环
        max_steps = 10
        for step in range(max_steps):
            print(f"\n--- 步骤 {step + 1}/{max_steps} ---")

            # 选择动作
            action = self.select_action_mcts(self.context)
            if not action:
                print("无法选择动作，攻击链终止")
                break

            # 执行动作
            result = self.execute_action(action)

            # 检查是否达成目标
            if self._check_target_achieved(target):
                print(f"\n✓ 攻击目标达成: {target}")
                self._print_summary()
                return True

            # 处理失败
            if not result['success']:
                print("动作执行失败，尝试回滚...")
                rollback_option = self.handle_failure(
                    action['action_id'],
                    'technical_error'  # 简化：假设是技术错误
                )

                # 执行回滚（简化）
                if rollback_option['type'] != 'none':
                    print(f"执行回滚: {rollback_option['description']}")
                    # 实际回滚逻辑...

                # 检查是否应终止
                if step > 5 and len(self.execution_history) < 3:
                    print("攻击进展缓慢，终止攻击链")
                    break

        print(f"\n✗ 攻击链未能在{max_steps}步内达成目标")
        self._print_summary()
        return False

    # ====== 辅助方法 ======

    def _prepare_parameters(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """准备动作参数"""
        parameters = {}

        # 如果有输入参数定义，使用默认值
        if 'input_arguments' in action:
            for arg_name, arg_info in action['input_arguments'].items():
                if 'default' in arg_info and arg_info['default'] is not None:
                    parameters[arg_name] = arg_info['default']

        # 从上下文中获取数据（简化）
        if self.context['available_data']:
            # 示例：如果动作需要凭证，尝试提供
            if 'credentials' in self.context['available_data']:
                # 简化的参数映射
                pass

        return parameters

    def _extract_data_from_result(self, result, action: Dict[str, Any]) -> Dict[str, Any]:
        """从执行结果中提取数据"""
        extracted = {}

        # 使用动作库的数据提取功能
        credentials = self.library.find_reusable_data("credentials")
        file_paths = self.library.find_reusable_data("file_paths")

        if credentials:
            extracted['credentials'] = [c['value'] for c in credentials[-3:]]  # 最近3个

        if file_paths:
            extracted['file_paths'] = [p['value'] for p in file_paths[-3:]]

        # 基于动作类型的特定提取
        tactic = action.get('tactic', '')
        if tactic == 'credential-access' and result.output:
            # 简化：假设输出包含凭证信息
            if 'hash' in result.output.lower() or 'password' in result.output.lower():
                extracted['credentials'] = extracted.get('credentials', []) + ['extracted_from_output']

        return extracted

    def _update_context(self, action_id: str, result, extracted_data: Dict[str, Any]):
        """更新算法上下文"""
        # 添加动作到历史
        self.context['previous_actions'].append(action_id)

        # 更新可用数据
        for data_type, data_values in extracted_data.items():
            if data_type not in self.context['available_data']:
                self.context['available_data'][data_type] = []

            if isinstance(data_values, list):
                self.context['available_data'][data_type].extend(data_values)
            else:
                self.context['available_data'][data_type].append(data_values)

        # 检查权限提升
        action = self.library._get_test_by_id(action_id)
        if action and action.requires_elevation() and result.success:
            self.context['current_privileges']['elevated'] = True
            print("✓ 权限提升成功，现在拥有管理员权限")

    def _check_target_achieved(self, target: str) -> bool:
        """检查是否达成攻击目标（简化）"""
        # 简化实现：检查是否执行了关键动作
        critical_techniques = ['T1003', 'T1078', 'T1087']  # 示例关键技术

        executed_techs = [
            entry.get('technique_id', '')
            for entry in self.execution_history
            if entry.get('success')
        ]

        # 如果执行了所有关键技术，假设达成目标
        for tech in critical_techniques[:2]:  # 只检查前2个
            if tech not in executed_techs:
                return False

        return len(self.execution_history) >= 3  # 至少执行了3个动作

    def _print_summary(self):
        """打印攻击链摘要"""
        print(f"\n{'='*60}")
        print("攻击链摘要")
        print(f"{'='*60}")

        total_actions = len(self.execution_history)
        successful = sum(1 for entry in self.execution_history if entry.get('success', False))

        print(f"总执行动作: {total_actions}")
        print(f"成功动作: {successful} ({successful/total_actions*100:.1f}%)")

        if self.execution_history:
            print("\n执行历史:")
            for i, entry in enumerate(self.execution_history[-5:], 1):  # 最近5个
                status = '✓' if entry.get('success') else '✗'
                name = entry.get('action_name', '未知')
                print(f"  {i}. {status} {name}")

        # 可用数据
        if self.context['available_data']:
            print("\n收集的数据:")
            for data_type, values in self.context['available_data'].items():
                print(f"  {data_type}: {len(values)} 项")

# ====== 主程序 ======

def main():
    """主程序：演示红队算法集成"""

    # 设置atomics路径
    atomics_path = r"D:\ZeroAPT_Build\ALBuilding\atomics"

    if not os.path.exists(atomics_path):
        print(f"错误: atomics路径不存在: {atomics_path}")
        print("请修改atomics_path变量指向正确的atomics文件夹")
        return

    print("红队算法集成演示")
    print("=" * 60)

    try:
        # 1. 初始化红队算法
        red_team = RedTeamAlgorithm(atomics_path)

        # 2. 运行攻击链演示
        target = "获取系统凭证并提升权限"
        success = red_team.run_attack_chain(target)

        # 3. 演示其他功能
        print(f"\n{'='*60}")
        print("其他功能演示")
        print(f"{'='*60}")

        # 上下文感知建议
        print("\n1. 上下文感知动作建议:")
        suggestions = red_team.library.suggest_actions_for_context(red_team.context)
        if suggestions:
            print(f"  基于当前上下文，建议以下动作:")
            for i, suggestion in enumerate(suggestions[:3], 1):
                action = suggestion['action']
                print(f"    {i}. {action['name']} (评分: {suggestion['score']:.2f})")

        # 数据重用
        print("\n2. 数据重用演示:")
        if red_team.context['available_data']:
            for data_type in ['credentials', 'file_paths']:
                if data_type in red_team.context['available_data']:
                    actions_needing = red_team.library.get_actions_requiring_data(data_type)
                    print(f"  {data_type}: {len(actions_needing)} 个动作需要此数据")

        print(f"\n{'='*60}")
        print("演示完成")
        print(f"{'='*60}")

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()