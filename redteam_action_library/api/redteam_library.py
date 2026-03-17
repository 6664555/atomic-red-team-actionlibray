"""
RedTeamActionLibrary - Main API class for LLM+MCTS red team algorithm integration
"""

import json
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta

from ..management.action_library import ActionLibrary
from ..management.result_store import ExecutionResultStore
from ..core.atomic_test import AtomicTest
from ..core.execution_result import ExecutionResult


class RedTeamActionLibrary:
    """
    Main interface for red team algorithm integration.
    Provides APIs for LLM layer building, MCTS action selection, and execution.
    """

    def __init__(self, atomics_path: str):
        """Initialize the action library"""
        self.library = ActionLibrary()
        self.library.load_atomics_folder(atomics_path)

        # Filter for Windows and post-exploitation
        self.library = self.library.filter_by_platform('windows')
        self.library = self.library.filter_post_exploitation()

        self.execution_results = ExecutionResultStore()
        self.execution_history: List[Dict[str, Any]] = []

    # ====== LLM Layer Building Interface ======

    def scan_for_layer_building(self, current_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Provide action library scan results for LLM layer building.

        Returns hierarchical action information suitable for LLM understanding.
        """
        if current_context is None:
            current_context = {}

        return {
            'tactics': self.get_tactics_with_counts(),
            'techniques_by_tactic': self.get_techniques_grouped_by_tactic(),
            'actions_by_technique': self.get_actions_grouped_by_technique(),
            'context_suggestions': self.suggest_actions_for_context(current_context),
            'summary': self.get_library_summary(),
        }

    def get_tactics_with_counts(self) -> List[Dict[str, Any]]:
        """Get all tactics with technique and test counts"""
        tactics = []
        for tactic in self.library.get_tactics():
            techniques = self.library.get_techniques_for_tactic(tactic)
            test_count = sum(len(tech.tests) for tech in techniques)
            tactics.append({
                'tactic': tactic,
                'technique_count': len(techniques),
                'test_count': test_count,
                'description': self._get_tactic_description(tactic),
            })
        return sorted(tactics, key=lambda x: x['tactic'])

    def get_techniques_grouped_by_tactic(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get techniques grouped by tactic"""
        result = {}
        for tactic in self.library.get_tactics():
            techniques = self.library.get_techniques_for_tactic(tactic)
            tech_list = []
            for tech in techniques:
                tech_list.append({
                    'technique_id': tech.technique_id,
                    'display_name': tech.display_name,
                    'test_count': len(tech.tests),
                    'requires_elevation_count': len(tech.get_tests_requiring_elevation()),
                })
            result[tactic] = tech_list
        return result

    def get_actions_grouped_by_technique(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get atomic tests grouped by technique"""
        result = {}
        for tech_id, technique in self.library.techniques.items():
            action_list = []
            for test in technique.tests:
                action_list.append({
                    'action_id': test.guid,
                    'name': test.name,
                    'description': test.description,
                    'requires_elevation': test.requires_elevation(),
                    'input_arguments': list(test.input_arguments.keys()),
                    'dependencies': len(test.dependencies),
                })
            result[tech_id] = action_list
        return result

    def get_library_summary(self) -> Dict[str, Any]:
        """Get summary of the action library"""
        total_tests = self.library.get_total_tests()
        total_techniques = len(self.library.techniques)
        tactics = self.library.get_tactics()

        # Count tests requiring elevation
        elevation_tests = 0
        for technique in self.library.techniques.values():
            elevation_tests += len(technique.get_tests_requiring_elevation())

        return {
            'total_tests': total_tests,
            'total_techniques': total_techniques,
            'tactics_count': len(tactics),
            'elevation_required_tests': elevation_tests,
            'tactics': tactics,
        }

    # ====== MCTS Action Selection Interface ======

    def get_available_actions(self, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Get available actions for MCTS selection.

        Filters can include:
        - tactic: filter by tactic
        - technique_id: filter by technique ID
        - requires_elevation: filter by elevation requirement
        - success_rate: filter by historical success rate
        - dependency_satisfied: only include actions with satisfied dependencies
        """
        if filters is None:
            filters = {}

        actions = []
        for tech_id, technique in self.library.techniques.items():
            # Apply tactic filter
            if 'tactic' in filters and technique.tactic != filters['tactic']:
                continue

            for test in technique.tests:
                # Apply elevation filter
                if 'requires_elevation' in filters:
                    if filters['requires_elevation'] != test.requires_elevation():
                        continue

                # Apply dependency filter
                if filters.get('dependency_satisfied', False):
                    missing_deps = test.get_missing_dependencies()
                    if missing_deps:
                        continue

                # Calculate success rate if requested
                success_rate = None
                if 'success_rate' in filters:
                    success_rate = self._calculate_success_rate(test.guid)
                    min_rate = filters['success_rate']
                    if isinstance(min_rate, (int, float)) and success_rate < min_rate:
                        continue

                action_info = {
                    'action_id': test.guid,
                    'name': test.name,
                    'technique_id': tech_id,
                    'technique_name': technique.display_name,
                    'tactic': technique.tactic,
                    'description': test.description,
                    'requires_elevation': test.requires_elevation(),
                    'input_arguments': {
                        name: arg.to_dict()
                        for name, arg in test.input_arguments.items()
                    },
                    'dependencies': len(test.dependencies),
                    'success_rate': success_rate,
                }
                actions.append(action_info)

        return actions

    def get_action_graph_info(self, action_id: str) -> Dict[str, Any]:
        """
        Get graph information for an action (preconditions, post-effects, dependencies).

        Used for MCTS state transition calculations.
        """
        test = self._get_test_by_id(action_id)
        if not test:
            return {}

        # Get prerequisite information
        prerequisites = {}
        for dep in test.dependencies:
            prerequisites[dep.description] = {
                'satisfied': dep.check(),
                'auto_get_available': dep.get_prereq_command is not None,
            }

        # Estimate post-effects based on technique and description
        post_effects = self._estimate_post_effects(test)

        # Get related actions (same technique, same tactic)
        related_actions = self._get_related_actions(action_id)

        return {
            'action_id': action_id,
            'prerequisites': prerequisites,
            'post_effects': post_effects,
            'related_actions': related_actions,
            'complexity_score': self._calculate_complexity_score(test),
        }

    def estimate_success_probability(self, action_id: str,
                                    context: Dict[str, Any]) -> float:
        """
        Estimate success probability of an action in given context.

        Context can include:
        - current_privileges: elevation status
        - network_environment: domain joined, internet access
        - previous_actions: list of previously executed actions
        - available_data: credentials, file paths, etc.
        """
        test = self._get_test_by_id(action_id)
        if not test:
            return 0.0

        base_probability = 0.7  # Base assumption

        # Adjust based on elevation requirement
        if test.requires_elevation():
            has_elevation = context.get('current_privileges', {}).get('elevated', False)
            if not has_elevation:
                base_probability *= 0.3

        # Adjust based on dependencies
        missing_deps = test.get_missing_dependencies()
        if missing_deps:
            base_probability *= 0.5

        # Adjust based on historical success rate
        historical_rate = self._calculate_success_rate(action_id)
        if historical_rate is not None:
            base_probability = (base_probability + historical_rate) / 2

        # Adjust based on available data
        required_data_types = self._get_required_data_types(test)
        available_data = context.get('available_data', {})
        for data_type in required_data_types:
            if data_type not in available_data or not available_data[data_type]:
                base_probability *= 0.8

        return min(max(base_probability, 0.0), 1.0)

    # ====== Action Execution Interface (Invoke-AtomicTest compatible) ======

    def execute_action(self, action_id: str, parameters: Dict[str, Any] = None,
                      get_prereqs: bool = False) -> ExecutionResult:
        """
        Execute an action, with support for GetPrereqs mode.

        Args:
            action_id: The GUID of the atomic test
            parameters: Input arguments for the test
            get_prereqs: If True, only get prerequisites (like -GetPrereqs flag)

        Returns:
            ExecutionResult with success status and output
        """
        test = self._get_test_by_id(action_id)
        if not test:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Action not found: {action_id}",
                exit_code=-1,
                duration=0.0,
                action_id=action_id,
            )

        if get_prereqs:
            return self.get_prerequisites(action_id)

        # Validate and prepare parameters
        if parameters is None:
            parameters = {}

        try:
            validated_params = test.validate_input_arguments(parameters)
        except ValueError as e:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Invalid parameters: {e}",
                exit_code=-1,
                duration=0.0,
                action_id=action_id,
            )

        # Check dependencies
        missing_deps = test.get_missing_dependencies()
        if missing_deps:
            dep_names = [dep.description for dep in missing_deps]
            return ExecutionResult(
                success=False,
                output="",
                error=f"Missing dependencies: {', '.join(dep_names)}",
                exit_code=-1,
                duration=0.0,
                action_id=action_id,
            )

        # Execute the test
        if not test.executor:
            return ExecutionResult(
                success=False,
                output="",
                error="No executor defined for this test",
                exit_code=-1,
                duration=0.0,
                action_id=action_id,
            )

        try:
            result = test.executor.execute(
                command=test.executor.command,
                arguments=validated_params,
                timeout=120
            )
            result.action_id = action_id
            result.technique_id = test.attack_technique
            result.parameters = validated_params

            # Store the result
            self.execution_results.store(action_id, result)

            # Add to history
            self.execution_history.append({
                'timestamp': datetime.now(),
                'action_id': action_id,
                'technique_id': test.attack_technique,
                'success': result.success,
                'duration': result.duration,
            })

            return result
        except Exception as e:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Execution error: {e}",
                exit_code=-1,
                duration=0.0,
                action_id=action_id,
                technique_id=test.attack_technique,
            )

    def get_prerequisites(self, action_id: str) -> ExecutionResult:
        """Get prerequisites for an action (like Invoke-AtomicTest -GetPrereqs)"""
        test = self._get_test_by_id(action_id)
        if not test:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Action not found: {action_id}",
                exit_code=-1,
                duration=0.0,
                action_id=action_id,
            )

        output_lines = []
        error_lines = []

        # Check each dependency
        for dep in test.dependencies:
            output_lines.append(f"Checking: {dep.description}")
            if dep.check():
                output_lines.append(f"  ✓ Already satisfied")
            else:
                output_lines.append(f"  ✗ Missing")
                if dep.get_prereq_command:
                    output_lines.append(f"  Running get-prereq command...")
                    try:
                        # Execute get-prereq command
                        import subprocess
                        result = subprocess.run(
                            dep.get_prereq_command,
                            shell=True,
                            capture_output=True,
                            text=True,
                            timeout=60
                        )
                        if result.returncode == 0:
                            output_lines.append(f"  ✓ Successfully installed")
                        else:
                            output_lines.append(f"  ✗ Failed: {result.stderr}")
                            error_lines.append(f"Failed to get prerequisite: {dep.description}")
                    except Exception as e:
                        output_lines.append(f"  ✗ Error: {e}")
                        error_lines.append(f"Error getting prerequisite: {dep.description}")

        output = "\n".join(output_lines)
        error = "\n".join(error_lines)

        success = len(error_lines) == 0

        return ExecutionResult(
            success=success,
            output=output,
            error=error,
            exit_code=0 if success else 1,
            duration=0.0,
            action_id=action_id,
            technique_id=test.attack_technique,
        )

    def check_prerequisites(self, action_id: str) -> Dict[str, bool]:
        """Check if all prerequisites for an action are satisfied"""
        test = self._get_test_by_id(action_id)
        if not test:
            return {}

        results = {}
        for dep in test.dependencies:
            results[dep.description] = dep.check()
        return results

    # ====== Execution Result Store Interface ======

    def store_execution_result(self, action_id: str, result: ExecutionResult,
                              extracted_data: Dict[str, Any] = None) -> None:
        """Store an execution result with extracted data"""
        self.execution_results.store(action_id, result, extracted_data)

    def get_execution_results(self, filter_keys: List[str] = None) -> List[Dict[str, Any]]:
        """Get execution results, optionally filtered"""
        # For now, return all results
        # TODO: Implement filtering based on filter_keys
        return self.execution_results.query()

    def find_reusable_data(self, data_type: str) -> List[Dict[str, Any]]:
        """Find reusable data of a specific type (credentials, file paths, etc.)"""
        return self.execution_results.find_reusable_data(data_type)

    # ====== Context-Aware Interface ======

    def suggest_actions_for_context(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Suggest actions based on current context"""
        suggestions = []

        # Extract context information
        current_privileges = context.get('current_privileges', {})
        is_elevated = current_privileges.get('elevated', False)
        available_data = context.get('available_data', {})
        previous_actions = context.get('previous_actions', [])

        # Get all available actions
        all_actions = self.get_available_actions()

        for action in all_actions:
            score = 0.0

            # Elevation matching
            if action['requires_elevation'] == is_elevated:
                score += 0.3
            elif not action['requires_elevation']:
                # Doesn't require elevation, always okay
                score += 0.2

            # Data availability
            required_data = self._get_required_data_types_for_action(action['action_id'])
            if required_data:
                data_available = all(
                    data_type in available_data and available_data[data_type]
                    for data_type in required_data
                )
                if data_available:
                    score += 0.4

            # Tactical progression
            if previous_actions:
                last_action = self._get_test_by_id(previous_actions[-1])
                if last_action:
                    # Prefer same tactic for chaining
                    current_tactic = action['tactic']
                    last_tactic = last_action.attack_technique
                    if current_tactic == last_tactic:
                        score += 0.2

            if score > 0.5:
                suggestions.append({
                    'action': action,
                    'score': score,
                    'reason': self._generate_suggestion_reason(action, context),
                })

        # Sort by score
        suggestions.sort(key=lambda x: x['score'], reverse=True)
        return suggestions[:10]  # Return top 10 suggestions

    def get_actions_requiring_data(self, data_type: str) -> List[Dict[str, Any]]:
        """Get actions that require specific type of data"""
        actions = []
        for tech_id, technique in self.library.techniques.items():
            for test in technique.tests:
                # Check if test requires this data type
                # This is a simplified check - in reality, would need to parse descriptions
                if self._action_requires_data_type(test, data_type):
                    actions.append({
                        'action_id': test.guid,
                        'name': test.name,
                        'technique_id': tech_id,
                        'technique_name': technique.display_name,
                        'description': test.description,
                    })
        return actions

    # ====== Rollback Support ======

    def get_rollback_options(self, failed_action_id: str,
                            failure_reason: str) -> List[Dict[str, Any]]:
        """Get rollback options when an action fails"""
        options = []

        # Option 1: Try same action with different parameters
        test = self._get_test_by_id(failed_action_id)
        if test:
            options.append({
                'type': 'retry',
                'action_id': failed_action_id,
                'description': 'Retry the same action with adjusted parameters',
                'risk': 'low',
            })

        # Option 2: Try alternative action in same technique
        if test:
            tech_id = test.attack_technique
            technique = self.library.get_technique(tech_id)
            if technique:
                alt_tests = [t for t in technique.tests if t.guid != failed_action_id]
                for alt_test in alt_tests:
                    options.append({
                        'type': 'alternative',
                        'action_id': alt_test.guid,
                        'description': f'Try alternative: {alt_test.name}',
                        'risk': 'medium',
                    })

        # Option 3: Fall back to previous step
        if self.execution_history:
            last_success = None
            for entry in reversed(self.execution_history):
                if entry.get('success'):
                    last_success = entry
                    break

            if last_success:
                options.append({
                    'type': 'fallback',
                    'action_id': last_success['action_id'],
                    'description': f'Fall back to last successful action',
                    'risk': 'low',
                })

        # Option 4: Switch to different technique/tactic
        if test:
            current_tactic = technique.tactic if technique else None
            if current_tactic:
                # Find techniques in same tactic
                same_tactic_techs = self.library.get_techniques_for_tactic(current_tactic)
                for tech in same_tactic_techs:
                    if tech.technique_id != tech_id:
                        for alt_test in tech.tests:
                            options.append({
                                'type': 'tactical_shift',
                                'action_id': alt_test.guid,
                                'description': f'Shift to {tech.display_name}: {alt_test.name}',
                                'risk': 'high',
                            })

        return options

    # ====== Helper Methods ======

    def _get_test_by_id(self, action_id: str) -> Optional[AtomicTest]:
        """Find a test by its GUID"""
        for technique in self.library.techniques.values():
            for test in technique.tests:
                if test.guid == action_id:
                    return test
        return None

    def _calculate_success_rate(self, action_id: str) -> Optional[float]:
        """Calculate historical success rate for an action"""
        results = self.execution_results.query(action_id=action_id)
        if not results:
            return None

        successful = sum(1 for r in results if r.get('success', False))
        return successful / len(results)

    def _estimate_post_effects(self, test: AtomicTest) -> Dict[str, Any]:
        """Estimate post-effects of an action based on technique and description"""
        effects = {
            'privileges': 'unknown',
            'data_access': 'unknown',
            'persistence': 'unknown',
            'lateral_access': 'unknown',
        }

        # Simple keyword-based estimation
        description = test.description.lower()
        technique_id = test.attack_technique.lower()

        if 'credential' in description or 'password' in description or 'hash' in description:
            effects['data_access'] = 'credentials'

        if 'privilege' in description or 'elevation' in description:
            effects['privileges'] = 'elevated'

        if 'persist' in description or 'startup' in description:
            effects['persistence'] = 'established'

        if 'lateral' in description or 'remote' in description:
            effects['lateral_access'] = 'enabled'

        return effects

    def _get_related_actions(self, action_id: str) -> List[Dict[str, Any]]:
        """Get actions related to the given action"""
        test = self._get_test_by_id(action_id)
        if not test:
            return []

        related = []
        technique_id = test.attack_technique

        # Same technique
        technique = self.library.get_technique(technique_id)
        if technique:
            for other_test in technique.tests:
                if other_test.guid != action_id:
                    related.append({
                        'action_id': other_test.guid,
                        'name': other_test.name,
                        'relation': 'same_technique',
                    })

        # Same tactic
        tactic = technique.tactic if technique else None
        if tactic:
            same_tactic_techs = self.library.get_techniques_for_tactic(tactic)
            for tech in same_tactic_techs:
                if tech.technique_id != technique_id:
                    for other_test in tech.tests[:2]:  # Limit to 2 per technique
                        related.append({
                            'action_id': other_test.guid,
                            'name': other_test.name,
                            'relation': 'same_tactic',
                        })

        return related[:10]  # Limit total

    def _calculate_complexity_score(self, test: AtomicTest) -> float:
        """Calculate complexity score for an action (0-1)"""
        score = 0.0

        # Based on dependencies
        score += min(len(test.dependencies) * 0.1, 0.3)

        # Based on input arguments
        score += min(len(test.input_arguments) * 0.05, 0.2)

        # Based on elevation requirement
        if test.requires_elevation():
            score += 0.2

        # Based on description length (proxy for complexity)
        desc_length = len(test.description)
        if desc_length > 500:
            score += 0.3
        elif desc_length > 200:
            score += 0.1

        return min(score, 1.0)

    def _get_required_data_types(self, test: AtomicTest) -> List[str]:
        """Get data types required by an action"""
        required = []

        # Simple keyword analysis
        description = test.description.lower()

        if any(word in description for word in ['credential', 'password', 'hash', 'ntlm']):
            required.append('credentials')

        if any(word in description for word in ['file', 'path', 'directory', 'folder']):
            required.append('file_paths')

        if any(word in description for word in ['network', 'ip', 'port', 'domain']):
            required.append('network_info')

        return required

    def _get_required_data_types_for_action(self, action_id: str) -> List[str]:
        """Get data types required by an action (by ID)"""
        test = self._get_test_by_id(action_id)
        if not test:
            return []
        return self._get_required_data_types(test)

    def _action_requires_data_type(self, test: AtomicTest, data_type: str) -> bool:
        """Check if an action requires a specific data type"""
        required_types = self._get_required_data_types(test)
        return data_type in required_types

    def _get_tactic_description(self, tactic: str) -> str:
        """Get human-readable description for a tactic"""
        descriptions = {
            'privilege-escalation': 'Gain higher-level permissions',
            'defense-evasion': 'Avoid being detected',
            'credential-access': 'Steal credentials like passwords or hashes',
            'discovery': 'Explore system and network information',
            'lateral-movement': 'Move through the network',
            'collection': 'Gather data of interest',
            'command-and-control': 'Communicate with controlled systems',
            'exfiltration': 'Steal data from the network',
            'impact': 'Disrupt availability or integrity',
            'persistence': 'Maintain foothold after initial access',
            'execution': 'Run malicious code',
        }
        return descriptions.get(tactic, 'Unknown tactic')

    def _generate_suggestion_reason(self, action: Dict[str, Any],
                                   context: Dict[str, Any]) -> str:
        """Generate human-readable reason for suggestion"""
        reasons = []

        if action['requires_elevation'] == context.get('current_privileges', {}).get('elevated', False):
            reasons.append('matches current privilege level')

        required_data = self._get_required_data_types_for_action(action['action_id'])
        if required_data:
            available_data = context.get('available_data', {})
            if all(data_type in available_data for data_type in required_data):
                reasons.append('has required data available')

        if reasons:
            return '; '.join(reasons)
        return 'general recommendation'

    def search_tests(self, keyword: str, search_fields: List[str] = None) -> List[Any]:
        """
        Search tests by keyword in specified fields.

        Args:
            keyword: Search keyword
            search_fields: Fields to search (default: ["name", "description"])

        Returns:
            List of matching AtomicTest objects
        """
        if search_fields is None:
            search_fields = ["name", "description"]

        results = []
        for technique in self.library.techniques.values():
            for test in technique.tests:
                for field in search_fields:
                    if hasattr(test, field):
                        value = getattr(test, field, "")
                        if keyword.lower() in str(value).lower():
                            results.append(test)
                            break  # Don't add same test multiple times
        return results

    def to_dict(self) -> Dict[str, Any]:
        """Convert library to dictionary representation"""
        return {
            'library': self.library.to_dict(),
            'execution_results': self.execution_results.to_dict(),
            'history_length': len(self.execution_history),
        }