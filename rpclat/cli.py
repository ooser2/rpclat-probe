from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .models import EndpointReport
from .probe import probe_endpoints, read_endpoints


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='rpclat',
        description='Measure JSON-RPC latency and block freshness across endpoints.',
    )
    parser.add_argument(
        'endpoints', type=Path, help='file with one endpoint URL per line'
    )
    parser.add_argument(
        '--samples', type=int, default=5, help='requests per endpoint (default: 5)'
    )
    parser.add_argument(
        '--timeout', type=float, default=5.0, help='request timeout in seconds'
    )
    parser.add_argument(
        '--json', action='store_true', dest='as_json', help='emit JSON instead of a table'
    )
    return parser


def report_to_dict(report: EndpointReport) -> dict:
    summary = report.latency_summary()
    return {
        'endpoint': report.endpoint.display_name(),
        'ok': report.ok_count(),
        'errors': report.error_count(),
        'latest_block': report.latest_block(),
        'latency_ms': {key: round(value, 2) for key, value in summary.items()},
        'error_types': report.error_names(),
    }


def print_table(reports: list[EndpointReport]) -> None:
    header = '{:<34} {:>3} {:>8} {:>8} {:>8} {:>8} {:>10}'.format(
        'endpoint', 'ok', 'min', 'median', 'p95', 'max', 'block'
    )
    print(header)
    for report in reports:
        summary = report.latency_summary()
        block = report.latest_block()
        block_text = str(block) if block is not None else '-'
        if summary:
            values = (
                summary['min'], summary['median'], summary['p95'], summary['max']
            )
            print(
                '{:<34} {:>3} {:>8.1f} {:>8.1f} {:>8.1f} {:>8.1f} {:>10}'.format(
                    report.endpoint.display_name(),
                    report.ok_count(),
                    values[0],
                    values[1],
                    values[2],
                    values[3],
                    block_text,
                )
            )
        else:
            print(
                '{:<34} {:>3} {:>8} {:>8} {:>8} {:>8} {:>10}'.format(
                    report.endpoint.display_name(),
                    report.ok_count(),
                    '-',
                    '-',
                    '-',
                    '-',
                    block_text,
                )
            )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.samples <= 0:
        parser.error('--samples must be positive')
    try:
        endpoints = read_endpoints(args.endpoints)
    except OSError as exc:
        print(f'cannot read endpoint file: {exc}', file=sys.stderr)
        return 2
    if not endpoints:
        print('endpoint file contains no usable URLs', file=sys.stderr)
        return 2
    reports = probe_endpoints(endpoints, args.samples, args.timeout)
    if args.as_json:
        print(json.dumps([report_to_dict(report) for report in reports], indent=2))
    else:
        print_table(reports)
    failed = [report for report in reports if report.ok_count() == 0]
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
