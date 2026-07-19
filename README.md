# speedtestnetwrap

Python wrapper for the official Ookla Speedtest CLI.

This module provides a lightweight interface around the official `speedtest`
command to:

- list nearby Speedtest servers
- run a test (optionally against a specific server)
- parse key metrics into a Python dictionary

It is meant to be used in scripts, but can be also run from terminal. Running this module from terminal yields a test against the closest server and returns basic parameters. For advanced CLI, use the original executable.

## Requirements

- Python 3.8+
- Official Ookla Speedtest CLI v1.2.0 installed and available on your system PATH
	(or pass the executable path explicitly)

Speedtest CLI download:
https://www.speedtest.net/apps/cli

## Important note about executable collisions

The wrapper expects the official Ookla `speedtest` executable.

Some systems also have an unofficial executable with the same name
(for example from the `speedtest-cli` Python package). If multiple `speedtest`
executables exist on PATH, pass the exact executable path when creating
`Speedtest(...)`.

## Installation

This project is intended for GitHub distribution (no PyPI currently).

Install from a local clone:

```bash
pip install .
```

Or install directly from GitHub using Git:

```bash
py -m pip install git+https://github.com/GiovanniKl/speedtestnetwrap.git
```
or without Git:
```bash
py -m pip install https://github.com/GiovanniKl/speedtestnetwrap/tarball/main
```

## Quick start

```python
from speedtestnetwrap import Speedtest

st = Speedtest()  # or Speedtest(executable="C:/path/to/speedtest.exe")

servers = st.get_servers()
print(servers[:3])

result = st.run()
```

## API

### `Speedtest(executable="speedtest")`

Creates a wrapper instance and validates the executable by running
`<executable> --version`.

- Raises `FileNotFoundError` if the executable cannot be found.

#### `Speedtest.get_servers()`

Runs:

- `speedtest --accept-license --accept-gdpr --format=json --servers`

Returns:

- list of server dictionaries on success
- `None` on CLI execution/JSON parsing errors

Also updates attributes:

- `stdout`: raw CLI JSON output (string)
- `lastjson`: parsed JSON object

#### `Speedtest.run(server_id=None, interface=None, ip=None, result2stdout=True, progress=True)`

Runs a speed test using JSONL output and streams events from the CLI.

Optional arguments:

- `server_id`: uses `--server-id=<id>`
- `interface`: uses `--interface=<interface>`
- `ip`: uses `--ip=<ip>`
- `result2stdout`: when `True`, prints the formatted test result to stdout
- `progress`: when `True`, draws a simple terminal progress bar for ping,
	download, and upload phases

Returns:

- parsed result dictionary on success
- `None` on CLI failure or missing final result payload

After a successful run, the wrapper also saves the final payload in attributes:

- `stdout`: pretty-printed JSON text for the latest result
- `lastjson`: parsed JSON object for the latest result

The returned JSON (dict) contains only the most-common parameters. They can be accessed with keys:

- `ping_ms`
- `jitter_ms`
- `download_mbps`
- `upload_mbps`
- `packet_loss_pct`
- `server_name`
- `server_location`
- `server_id`
- `isp`
- `result_url`

For the full result payload in full precision, the `lastjson` attribute can be accessed, see [Accessing raw output](#accessing-raw-output).


## Units and conversion

Speedtest machine-readable formats report bandwidth in bytes/second.

This wrapper converts bandwidth to Mbps with:

- `Mbps = bytes_per_second / 125000`

and rounds `ping`, `jitter`, `download`, and `upload` to 2 decimals.

## Accessing raw output

After `get_servers()` or `run()`, you can inspect:

- `Speedtest.stdout` for raw JSON text
- `Speedtest.lastjson` for parsed JSON

The JSON structure of the output is as follows

```text
lastjson (dict)
├─ type: str
├─ timestamp: str (ISO 8601 UTC)
├─ ping: dict
│  ├─ latency: float (ms)
│  ├─ jitter: float (ms)
│  ├─ low: float (ms)
│  └─ high: float (ms)
├─ download: dict
│  ├─ bandwidth: int (bytes/second)
│  ├─ bytes: int (bytes)
│  ├─ elapsed: int (ms)
│  └─ latency: dict
│     ├─ iqm: float (ms)
│     ├─ low: float (ms)
│     ├─ high: float (ms)
│     └─ jitter: float (ms)
├─ upload: dict
│  ├─ bandwidth: int (bytes/second)
│  ├─ bytes: int (bytes)
│  ├─ elapsed: int (ms)
│  └─ latency: dict
│     ├─ iqm: float (ms)
│     ├─ low: float (ms)
│     ├─ high: float (ms)
│     └─ jitter: float (ms)
├─ packetLoss: int|float|str (percent or "Not available")
├─ isp: str
├─ interface: dict
│  ├─ internalIp: str
│  ├─ name: str
│  ├─ macAddr: str
│  ├─ isVpn: bool
│  └─ externalIp: str
├─ server: dict
│  ├─ id: int|str
│  ├─ host: str
│  ├─ port: int
│  ├─ name: str
│  ├─ location: str
│  ├─ country: str
│  └─ ip: str
└─ result: dict
   ├─ id: str
   ├─ url: str
   └─ persisted: bool
```

For full test event details during `run()`, use the official CLI directly with
```bash
speedtest --accept-license --accept-gdpr --format=jsonl
```
if you need every intermediate payload.

## License

MIT. See `LICENSE`.

This project is provided as-is, without warranty of any kind. It is a wrapper
around Ookla's official Speedtest CLI and does not guarantee the CLI's
availability, correctness, performance, or output. Any results, side effects,
or damage caused by the external Speedtest CLI remain subject to Ookla's own
software, terms, and responsibility.
