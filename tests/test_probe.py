from pathlib import Path
import tempfile
import unittest

from rpclat.models import Endpoint, percentile
from rpclat.probe import (
    parse_block_number,
    probe_endpoint,
    probe_endpoints,
    read_endpoints,
)


class ParseBlockNumberTest(unittest.TestCase):
    def test_hex_value(self):
        self.assertEqual(parse_block_number('0x10'), 16)

    def test_non_hex_value(self):
        self.assertIsNone(parse_block_number('100'))
        self.assertIsNone(parse_block_number(None))


class EndpointFileTest(unittest.TestCase):
    def test_comments_and_blank_lines_are_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'endpoints.txt'
            path.write_text(
                '# providers\nhttps://rpc.invalid\n\nhttps://rpc2.invalid\n',
                encoding='utf-8',
            )
            endpoints = read_endpoints(path)
        self.assertEqual(
            [endpoint.url for endpoint in endpoints],
            ['https://rpc.invalid', 'https://rpc2.invalid'],
        )

    def test_empty_file_returns_no_endpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'empty.txt'
            path.write_text('# no providers\n\n', encoding='utf-8')
            endpoints = read_endpoints(path)
        self.assertEqual(endpoints, [])


class ProbeEndpointTest(unittest.TestCase):
    def test_successful_samples_include_latency_and_block(self):
        def transport(url, payload, timeout):
            return {'result': '0x10'}, 12.5

        report = probe_endpoint(
            Endpoint('https://rpc.invalid'), samples=2, transport=transport
        )
        self.assertEqual(report.ok_count(), 2)
        self.assertEqual(report.latest_block(), 16)
        self.assertEqual(report.latency_summary()['median'], 12.5)

    def test_transport_failure_becomes_error_sample(self):
        def transport(url, payload, timeout):
            raise OSError('offline')

        report = probe_endpoint(
            Endpoint('https://rpc.invalid'), samples=1, transport=transport
        )
        self.assertEqual(report.ok_count(), 0)
        self.assertEqual(report.error_count(), 1)
        self.assertIn('OSError', report.error_names())

    def test_samples_must_be_positive(self):
        def transport(url, payload, timeout):
            return {}, 1.0

        with self.assertRaises(ValueError):
            probe_endpoint(
                Endpoint('https://rpc.invalid'), samples=0, transport=transport
            )

    def test_probe_endpoints_keeps_order(self):
        endpoints = [
            Endpoint('https://a.invalid'),
            Endpoint('https://b.invalid'),
        ]

        def transport(url, payload, timeout):
            return {'result': '0x1'}, 1.0

        reports = probe_endpoints(endpoints, samples=1, transport=transport)
        self.assertEqual(
            [report.endpoint.url for report in reports],
            ['https://a.invalid', 'https://b.invalid'],
        )


class ReportSummaryTest(unittest.TestCase):
    def test_percentile_interpolates(self):
        self.assertEqual(percentile([10.0, 20.0], 0.5), 15.0)

    def test_empty_report_has_no_summary(self):
        def transport(url, payload, timeout):
            raise OSError('down')

        report = probe_endpoint(
            Endpoint('https://rpc.invalid'), samples=1, transport=transport
        )
        self.assertEqual(report.latency_summary(), {})
