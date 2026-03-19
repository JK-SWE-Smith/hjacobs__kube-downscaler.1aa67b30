import argparse
import os

VALID_RESOURCES = frozenset(
    ["deployments", "statefulsets", "stacks", "cronjobs", "horizontalpodautoscalers"]
)


def check_include_resources(value):
    resources = frozenset(value.split(","))
    if not resources <= VALID_RESOURCES:
        raise argparse.ArgumentTypeError(
            f"--include-resources argument should contain a subset of [{', '.join(sorted(VALID_RESOURCES))}]"
        )
    return value


def get_parser():
    """TODO: Implement this function"""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--include-resources",
        type=check_include_resources,
        help="Comma-separated list of resources to include"
    )
    return parser
