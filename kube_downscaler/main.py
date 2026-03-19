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
    parser = cmd.get_parser()
    args = parser.parse_args(args)

    logging.basicConfig(
        format="%(asctime)s %(levelname)s: %(message)s",
        level=logging.DEBUG if args.debug else logging.INFO,
    )

    config_str = ", ".join(f"{k}={v}" for k, v in sorted(vars(args).items()))
    logger.info(f"Downscaler v{__version__} started with {config_str}")

    if args.dry_run:
        logger.info("**DRY-RUN**: no downscaling will be performed!")

    return run_loop(
        args.once,
        args.namespace,
        args.include_resources,
        args.upscale_period,
        args.downscale_period,
        args.default_uptime,
        args.default_downtime,
        args.exclude_namespaces,
        args.exclude_deployments,
        args.grace_period,
        args.interval,
        args.dry_run,
        args.downtime_replicas,
        args.deployment_time_annotation,
        args.enable_events,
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
