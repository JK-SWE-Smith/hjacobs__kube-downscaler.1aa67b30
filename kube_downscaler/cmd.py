import argparse
import os

VALID_RESOURCES = frozenset(
    ["deployments", "statefulsets", "stacks", "cronjobs", "horizontalpodautoscalers"]
)


def check_include_resources(value):
    """Validate and parse the include-resources argument."""
    resources = [r.strip() for r in value.split(",")]
    invalid_resources = set(resources) - VALID_RESOURCES
    if invalid_resources:
        raise argparse.ArgumentTypeError(
            f"Invalid resources: {', '.join(sorted(invalid_resources))}. "
            f"Valid options are: {', '.join(sorted(VALID_RESOURCES))}"
        )
    return resources


def get_parser():
    """TODO: Implement this function"""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--include-resources",
        type=check_include_resources,
        help="Comma-separated list of resources to include"
    )
    return parser
