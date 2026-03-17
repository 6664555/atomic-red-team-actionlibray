"""
Test script for Red Team Action Library
"""

import sys
import os

# Add the library to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from redteam_action_library import RedTeamActionLibrary


def main():
    # Path to atomics folder
    atomics_path = r"D:\ZeroAPT_Build\ALBuilding\atomics"

    if not os.path.exists(atomics_path):
        print(f"Error: atomics path not found: {atomics_path}")
        return

    print(f"Testing Red Team Action Library with atomics from: {atomics_path}")
    print("=" * 60)

    try:
        # Initialize library
        print("1. Initializing library...")
        library = RedTeamActionLibrary(atomics_path)

        # Get summary
        print("2. Library summary:")
        summary = library.get_library_summary()
        print(f"   - Total techniques: {summary['total_techniques']}")
        print(f"   - Total tests: {summary['total_tests']}")
        print(f"   - Tactics: {', '.join(summary['tactics'])}")

        # Get tactics with counts
        print("3. Tactics with counts:")
        tactics = library.get_tactics_with_counts()
        for tactic in tactics:
            print(f"   - {tactic['tactic']}: {tactic['technique_count']} techniques, {tactic['test_count']} tests")

        # Get available actions (first few)
        print("4. First 5 available actions:")
        actions = library.get_available_actions()
        for i, action in enumerate(actions[:5]):
            print(f"   {i+1}. {action['name']} ({action['action_id']})")
            print(f"      Technique: {action['technique_id']}, Tactic: {action['tactic']}")

        # Try to find a specific test (like Gsecdump from T1003)
        print("5. Searching for credential dumping tests...")
        credential_tests = library.search_tests("credential")
        print(f"   Found {len(credential_tests)} tests with 'credential' in description")

        if credential_tests:
            test = credential_tests[0]
            print(f"   Example: {test.name} ({test.guid})")

            # Get action graph info
            print("6. Getting action graph info...")
            graph_info = library.get_action_graph_info(test.guid)
            if graph_info:
                print(f"   Prerequisites: {len(graph_info.get('prerequisites', {}))}")
                print(f"   Complexity score: {graph_info.get('complexity_score', 0):.2f}")

        # Test execution result store
        print("7. Testing execution result store...")
        credentials = library.find_reusable_data("credentials")
        print(f"   Stored credentials: {len(credentials)}")

        # Test context suggestions
        print("8. Testing context-aware suggestions...")
        context = {
            "current_privileges": {"elevated": False},
            "available_data": {"credentials": ["admin:hash123"]},
            "previous_actions": [],
        }
        suggestions = library.suggest_actions_for_context(context)
        print(f"   Context suggestions: {len(suggestions)}")

        print("\nTest completed successfully!")

    except Exception as e:
        print(f"\nError during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()