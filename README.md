# rpclat-probe

`rpclat-probe` probes JSON-RPC endpoints listed in a text file, collecting request latency and observed block height so that drift between providers can be compared under a fixed sampling policy.

## Motivation
Public and private JSON-RPC providers differ in tail latency and freshness. A small, dependency-free probe keeps the measurement method inspectable and reproducible.

## Behavior
- Reads one endpoint URL per line; blank lines and `#` comments are ignored.
- Sends an `eth_blockNumber` JSON-RPC request `--samples` times per endpoint.
- Records wall-clock milliseconds for each successful call.
- Computes count, min, median, p95, max, and latest block number.
- Reports endpoints that fail all samples with an error summary and non-zero exit status.
- Uses a fixed timeout per request; retries are intentionally excluded so latency is not hidden.

## Usage
```sh
python -m rpclat.cli endpoints.txt --samples 5
```
```text
endpoint                  ok  min   median  p95   max   block
https://rpc.invalid        5  41.2   55.0   71.4   71.4  19000001
```

## Edge cases
- Empty endpoint lists produce a usage error.
- Non-numeric block heights are retained as reported but excluded from freshness comparison.
- A timeout counts as a failed sample; partial success still prints statistics.
- `--samples` must be positive.

## Tests
```sh
python -m unittest discover -s tests
```

## Limitations
Latency includes local DNS and TLS setup. The probe is a comparison tool, not a production monitor. Failed samples are not retried, so provider failover is visible as errors rather than smoothed latency.
