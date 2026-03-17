"""
Command-line interface for Red Team Action Library
"""

import argparse
import sys
import json
from pathlib import Path

from ..api.redteam_library import RedTeamActionLibrary


def main():
    parser = argparse.ArgumentParser(
        description="Red Team Action Library for Windows Post-Exploitation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --atomics-path ./atomics --list-tactics
  %(prog)s --atomics-path ./atomics --list-techniques --tactic credential-access
  %(prog)s --atomics-path ./atomics --get-action T1003.001
  %(prog)s --atomics-path ./atomics --execute <GUID> --parameters '{"file_name": "test.txt"}'
        """
    )

    parser.add_argument(
        "--atomics-path",
        required=True,
        help="Path to atomics folder"
    )

    # Actions
    action_group = parser.add_argument_group("Actions")
    action_group.add_argument(
        "--list-tactics",
        action="store_true",
        help="List all tactics with counts"
    )
    action_group.add_argument(
        "--list-techniques",
        action="store_true",
        help="List all techniques"
    )
    action_group.add_argument(
        "--list-actions",
        action="store_true",
        help="List all atomic tests"
    )
    action_group.add_argument(
        "--get-action",
        help="Get details of a specific action by GUID"
    )
    action_group.add_argument(
        "--execute",
        help="Execute an action by GUID"
    )
    action_group.add_argument(
        "--get-prereqs",
        help="Get prerequisites for an action by GUID"
    )

    # Filters
    filter_group = parser.add_argument_group("Filters")
    filter_group.add_argument(
        "--tactic",
        help="Filter by tactic"
    )
    filter_group.add_argument(
        "--technique",
        help="Filter by technique ID"
    )
    filter_group.add_argument(
        "--platform",
        default="windows",
        help="Filter by platform (default: windows)"
    )

    # Output
    output_group = parser.add_argument_group("Output")
    output_group.add_argument(
        "--output-format",
        choices=["text", "json"],
        default="text",
        help="Output format"
    )
    output_group.add_argument(
        "--verbose",
        action="store_true",
        help="Verbose output"
    )

    # Parameters for execution
    parser.add_argument(
        "--parameters",
        help="JSON string of parameters for execution"
    )

    args = parser.parse_args()

    # Validate atomics path
    atomics_path = Path(args.atomics_path)
    if not atomics_path.exists():
        print(f"Error: atomics path does not exist: {atomics_path}")
        sys.exit(1)

    try:
        # Initialize library
        if args.verbose:
            print(f"Loading atomics from: {atomics_path}")

        library = RedTeamActionLibrary(str(atomics_path))

        if args.verbose:
            summary = library.get_library_summary()
            print(f"Loaded {summary['total_techniques']} techniques with {summary['total_tests']} tests")
            print(f"Tactics: {', '.join(summary['tactics'])}")

        # Handle actions
        if args.list_tactics:
            tactics = library.get_tactics_with_counts()
            if args.output_format == "json":
                print(json.dumps(tactics, indent=2))
            else:
                print("Tactics:")
                for tactic in tactics:
                    print(f"  {tactic['tactic']}: {tactic['technique_count']} techniques, {tactic['test_count']} tests")
                    if args.verbose:
                        print(f"    {tactic['description']}")

        elif args.list_techniques:
            if args.tactic:
                techniques = library.get_techniques_grouped_by_tactic().get(args.tactic, [])
            else:
                # Flatten all techniques
                all_techs = library.get_techniques_grouped_by_tactic()
                techniques = []
                for tech_list in all_techs.values():
                    techniques.extend(tech_list)

            if args.output_format == "json":
                print(json.dumps(techniques, indent=2))
            else:
                print("Techniques:")
                for tech in techniques:
                    print(f"  {tech['technique_id']}: {tech['display_name']}")
                    print(f"    Tests: {tech['test_count']}, Requires elevation: {tech['requires_elevation_count']}")

        elif args.list_actions:
            filters = {}
            if args.tactic:
                filters['tactic'] = args.tactic
            if args.technique:
                filters['technique_id'] = args.technique

            actions = library.get_available_actions(filters)

            if args.output_format == "json":
                print(json.dumps(actions, indent=2))
            else:
                print("Actions:")
                for action in actions:
                    print(f"  {action['action_id']}: {action['name']}")
                    print(f"    Technique: {action['technique_id']} ({action['technique_name']})")
                    print(f"    Tactic: {action['tactic']}")
                    print(f"    Elevation: {action['requires_elevation']}")
                    if args.verbose:
                        print(f"    Description: {action['description'][:100]}...")

        elif args.get_action:
            action_info = library.get_action_graph_info(args.get_action)
            if args.output_format == "json":
                print(json.dumps(action_info, indent=2))
            else:
                if not action_info:
                    print(f"Action not found: {args.get_action}")
                else:
                    print(f"Action: {args.get_action}")
                    print(f"Prerequisites:")
                    for desc, info in action_info.get('prerequisites', {}).items():
                        status = "✓" if info.get('satisfied') else "✗"
                        print(f"  {status} {desc}")
                    print(f"Complexity score: {action_info.get('complexity_score', 0):.2f}")

        elif args.execute:
            parameters = {}
            if args.parameters:
                try:
                    parameters = json.loads(args.parameters)
                except json.JSONDecodeError as e:
                    print(f"Error parsing parameters: {e}")
                    sys.exit(1)

            result = library.execute_action(args.execute, parameters)
            if args.output_format == "json":
                print(json.dumps(result.to_dict(), indent=2))
            else:
                print(f"Execution Result:")
                print(f"  Success: {result.success}")
                print(f"  Exit code: {result.exit_code}")
                print(f"  Duration: {result.duration:.2f}s")
                if result.output:
                    print(f"  Output:\n{result.output}")
                if result.error:
                    print(f"  Error:\n{result.error}")

        elif args.get_prereqs:
            result = library.get_prerequisites(args.get_prereqs)
            if args.output_format == "json":
                print(json.dumps(result.to_dict(), indent=2))
            else:
                print(f"Prerequisites for {args.get_prereqs}:")
                print(result.output)
                if result.error:
                    print(f"Errors:\n{result.error}")

        else:
            # No action specified, show summary
            summary = library.get_library_summary()
            if args.output_format == "json":
                print(json.dumps(summary, indent=2))
            else:
                print("Red Team Action Library")
                print("=" * 50)
                print(f"Total techniques: {summary['total_techniques']}")
                print(f"Total tests: {summary['total_tests']}")
                print(f"Tactics: {', '.join(summary['tactics'])}")
                print(f"Tests requiring elevation: {summary['elevation_required_tests']}")

    except Exception as e:
        print(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()