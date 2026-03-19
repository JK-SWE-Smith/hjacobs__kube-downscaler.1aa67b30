#!/usr/bin/env python3
import logging
import re
import time

from kube_downscaler import __version__
from kube_downscaler import cmd
from kube_downscaler import shutdown
from kube_downscaler.scaler import scale

logger = logging.getLogger("downscaler")


def main(args=None):
    """TODO: Implement this function"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Automatically scale Kubernetes deployments based on schedules"
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--namespace",
        "-n",
        default="",
        help="Namespace to filter deployments",
    )
    parser.add_argument(
        "--include-resources",
        default="deployment",
        help="Resources to include (comma-separated)",
    )
    parser.add_argument(
        "--upscale-period",
        default="09:00-17:00",
        help="Period to scale up",
    )
    parser.add_argument(
        "--downscale-period",
        default="17:00-09:00",
        help="Period to scale down",
    )
    parser.add_argument(
        "--default-uptime",
        default="Mon-Fri 09:00-17:00",
        help="Default uptime schedule",
    )
    parser.add_argument(
        "--default-downtime",
        default="Mon-Fri 17:00-09:00",
        help="Default downtime schedule",
    )
    parser.add_argument(
        "--exclude-namespaces",
        default="",
        help="Namespaces to exclude (comma-separated)",
    )
    parser.add_argument(
        "--exclude-deployments",
        default="",
        help="Deployments to exclude (comma-separated)",
    )
    parser.add_argument(
        "--grace-period",
        type=int,
        default=300,
        help="Grace period in seconds",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Check interval in seconds",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Dry run mode",
    )
    parser.add_argument(
        "--downtime-replicas",
        type=int,
        default=0,
        help="Number of replicas during downtime",
    )
    parser.add_argument(
        "--deployment-time-annotation",
        default="downscaler/time",
        help="Annotation for custom time",
    )
    parser.add_argument(
        "--enable-events",
        action="store_true",
        help="Enable events",
    )
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Run once and exit",
    )

    parsed_args = parser.parse_args(args)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s: %(message)s",
    )

    run_loop(
        run_once=parsed_args.run_once,
        namespace=parsed_args.namespace,
        include_resources=parsed_args.include_resources,
        upscale_period=parsed_args.upscale_period,
        downscale_period=parsed_args.downscale_period,
        default_uptime=parsed_args.default_uptime,
        default_downtime=parsed_args.default_downtime,
        exclude_namespaces=parsed_args.exclude_namespaces,
        exclude_deployments=parsed_args.exclude_deployments,
        grace_period=parsed_args.grace_period,
        interval=parsed_args.interval,
        dry_run=parsed_args.dry_run,
        downtime_replicas=parsed_args.downtime_replicas,
        deployment_time_annotation=parsed_args.deployment_time_annotation,
        enable_events=parsed_args.enable_events,
    )


def run_loop(run_once, namespace, include_resources, upscale_period,
    downscale_period, default_uptime, default_downtime, exclude_namespaces,
    exclude_deployments, grace_period, interval, dry_run, downtime_replicas,
    deployment_time_annotation=None, enable_events=False):
    """TODO: Implement this function"""
    from datetime import datetime, timedelta
    from kube_downscaler.scaler import scale
    
    # Load Kubernetes config
    try:
        import kubernetes.config
        kubernetes.config.load_incluster_config()
    except Exception:
        try:
            kubernetes.config.load_kube_config()
        except Exception as e:
            logger.error(f"Failed to load Kubernetes config: {e}")
            return 1

    if namespace is None:
        # Get all namespaces
        try:
            from kubernetes import client
            v1 = client.CoreV1Api()
            namespaces = v1.list_namespace()
            namespaces = [ns.metadata.name for ns in namespaces.items]
        except Exception as e:
            logger.error(f"Failed to list namespaces: {e}")
            return 1
    else:
        namespaces = [namespace]

    # Filter out excluded namespaces
    if exclude_namespaces:
        namespaces = [ns for ns in namespaces if ns not in exclude_namespaces]

    # Determine upscale/downscale periods
    upscale_period = upscale_period or default_uptime
    downscale_period = downscale_period or default_downtime

    def should_upscale():
        """Check if current time is within upscale period"""
        now = datetime.now()
        if not upscale_period:
            return True
        # Parse period like "09:00-17:00"
        try:
            start, end = upscale_period.split('-')
            start_h, start_m = map(int, start.split(':'))
            end_h, end_m = map(int, end.split(':'))
            current_minutes = now.hour * 60 + now.minute
            start_minutes = start_h * 60 + start_m
            end_minutes = end_h * 60 + end_m
            return start_minutes <= current_minutes < end_minutes
        except Exception:
            return True

    upscale = should_upscale()

    def execute():
        """Execute scaling for all namespaces"""
        upscale = should_upscale()
        target_replicas = 0 if not upscale else -1  # -1 means restore to original
        
        for ns in namespaces:
            try:
                scale(
                    namespace=ns,
                    include_resources=include_resources,
                    upscale_period=upscale_period,
                    downscale_period=downscale_period,
                    default_uptime=default_uptime,
                    default_downtime=default_downtime,
                    exclude_deployments=exclude_deployments,
                    grace_period=grace_period,
                    dry_run=dry_run,
                    downtime_replicas=downtime_replicas,
                    deployment_time_annotation=deployment_time_annotation,
                    enable_events=enable_events,
                )
            except Exception as e:
                logger.error(f"Error processing namespace {ns}: {e}")

    if run_once:
        execute()
    else:
        while not shutdown.shutdown:
            execute()
            logger.info(f"Sleeping for {interval} seconds...")
            time.sleep(interval)

    return 0
