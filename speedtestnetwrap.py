"""
Wrapper module for the official Ookla Speedtest CLI. This module
provides a convenient interface to run internet speed tests and retrieve
server information programmatically.

Build for Speedtest CLI version 1.2.0, downloadable from
https://www.speedtest.net/apps/cli.  Works best when the executable is
placed on the system PATH.  Beware of collisions with other executables
named "speedtest" (e.g., the unofficial Python package "speedtest-cli")
which creates an executable in Python Scripts folder.  If you have
multiple executables named "speedtest" on your system PATH, you can
specify the path to the official Ookla Speedtest CLI when instantiating
the Speedtest class.
"""

import subprocess
import json
import sys

__all__ = ["Speedtest"]
__version__ = "0.0.1"


class Speedtest:
    """Core of the wrapper for the official Ookla Speedtest CLI.

    This class provides methods to retrieve a list of nearby test
    servers and to run speed tests against a specified server.  It
    handles the execution of the CLI, captures its output, and formats
    the results into a clean dictionary for easy consumption.

    Parametes
    ---------
    executable : str, optional
        The command to invoke the official Ookla Speedtest CLI, usually
        a path to the executable or just name of executable if on PATH.
        Defaults to "speedtest".

    Attributes
    ----------
    base_command : list
        The base command list used to invoke the Speedtest CLI with
        necessary flags for non-interactive execution and JSON output.
    stdout : str
        The raw JSON output from the last run for debugging.
    lastjson : dict
        The parsed JSON output from the last run for advanced access.

    Methods
    -------
    get_servers()
        Retrieves a list of the nearest test servers.
    run()
        Runs the Speedtest measurement and returns a parsed dictionary
        of results.
    """
    def __init__(self, executable="speedtest"):
        # We use --accept-license and --accept-gdpr to prevent the CLI
        # from hanging on interactive user prompts during the first run.
        # We also enforce --format=json. Machine-readable formats output data
        # sizes in bytes and speeds in bytes per second.
        self.base_command = [
            executable,
            '--accept-license',
            '--accept-gdpr',
            '--format=jsonl'
        ]
        self.stdout = None
        self.lastjson = None
        self._test_exec()

    def _test_exec(self):
        """
        Tests if the specified executable is available in the system
        PATH.  Raises a FileNotFoundError if not found.
        """
        try:
            subprocess.run([self.base_command[0], '--version'], capture_output=True,
                           text=True, check=True)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"The specified executable '{self.base_command[0]}' was not found in the system"
                + " PATH."
            )

    def get_servers(self):
        """
        Retrieves a list of the nearest test servers.
        Utilizes the --servers flag.

        Returns
        -------
        list of dict
            A list of dictionaries, each representing a server with
            details such as id, name, location, and distance.
        """
        cmd = self.base_command.copy()
        cmd[-1] = '--format=json'  # Use standard JSON for server list
        cmd.append('--servers')

        try:
            process = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.stdout = process.stdout  # Store the raw JSON output for debugging or inspection
            raw_data = json.loads(process.stdout)
            self.lastjson = raw_data  # Store the parsed JSON for advanced access
            return raw_data.get('servers', [])
        except subprocess.CalledProcessError as e:
            print(f"Failed to retrieve servers. Exit code {e.returncode}: {e.stderr}")
            return None
        except json.JSONDecodeError:
            print("Error: Could not parse the JSON output for the server list.")
            return None

    def run(self, server_id=None, interface=None, ip=None, result2stdout=True, progress=True):
        """
        Runs the official Ookla Speedtest CLI measurement and returns a
        parsed dictionary with basic results.

        For more advanced output parameters, you can access the raw JSON
        output via the `lastjson` attribute.

        Parameters
        ----------
        server_id : str, optional
            Specify a server from the server list using its id.
        interface : str, optional
            Attempt to bind to the specified interface when connecting.
        ip : str, optional
            Attempt to bind to the specified IP address when connecting.
        result2stdout : bool, optional
            If True, prints the result of the speed test to stdout.
            Default is True.
        progress : bool, optional
            If True, displays a simple command-line progress bar for
            ping, download, and upload tests.  Default is True.

        Returns
        -------
        dict
            A dictionary containing the basic parsed results of the
            speed test, including ping, jitter, download/upload speeds,
            packet loss, server information, ISP, and result URL.
        """
        cmd = self.base_command.copy()

        # Append optional flags if provided
        if server_id:
            cmd.append(f'--server-id={server_id}')
        if interface:
            cmd.append(f'--interface={interface}')
        if ip:
            cmd.append(f'--ip={ip}')

        try:
            # Popen allows us to read the stdout stream live instead of waiting for the end
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            final_result = None

            # Iterate through the output line by line as it is generated
            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    msg_type = data.get("type")

                    # Ookla's JSONL emits different types of events. We look for the progress ones.
                    if msg_type == "ping" and progress:
                        progress = data.get("ping", {}).get("progress", 0)
                        self._draw_progress_bar("Ping", progress)

                    elif msg_type == "download" and progress:
                        progress = data.get("download", {}).get("progress", 0)
                        self._draw_progress_bar("Download", progress)

                    elif msg_type == "upload" and progress:
                        progress = data.get("upload", {}).get("progress", 0)
                        self._draw_progress_bar("Upload", progress)

                    elif msg_type == "result":
                        final_result = data  # the final payload containing all metrics
                        if progress:
                            sys.stdout.write("\nTest Complete!\n")
                            sys.stdout.flush()

                except json.JSONDecodeError:
                    pass

            process.wait()  # Wait for the process to actually terminate

            if process.returncode != 0:  # Handle fatal errors (non-zero exit codes)
                error_msg = process.stderr.read()
                print(f"\nSpeedtest failed. Exit code {process.returncode}: {error_msg}")
                return None

            if final_result:
                self.stdout = json.dumps(final_result, indent=2)  # Store the raw JSON output for debugging or inspection
                self.lastjson = final_result  # Store the parsed JSON for advanced access
                res_out = self._format_results(final_result)
                self._print_results(res_out) if result2stdout else None
                return res_out
            return None

        except FileNotFoundError:
            raise FileNotFoundError(
                f"The executable '{self.base_command[0]}' was not found in the system PATH."
            )

    def _draw_progress_bar(self, test_name, progress_float):
        """
        Draws a simple command-line progress bar.
        progress_float is expected to be a value between 0.0 and 1.0.
        """
        bar_length = 40
        filled_length = int(bar_length * progress_float)
        bar = '█' * filled_length + '-' * (bar_length - filled_length)
        percent = int(progress_float * 100)

        sys.stdout.write(f'\r{test_name:10} |{bar}| {percent}% ')
        sys.stdout.flush()

    def _format_results(self, data):
        """
        Formats the raw JSON output into a clean dictionary.
        Converts bandwidth from bytes per second to Mbps.
        """
        # The bytes per second measurements can be transformed into the human-readable
        # output format default unit of megabits (Mbps) by dividing by 125,000.
        download_mbps = data['download']['bandwidth'] / 125000
        upload_mbps = data['upload']['bandwidth'] / 125000

        # Packet loss is represented as a percentage, or "Not available"
        # when unavailable in the network environment.
        packet_loss = data.get('packetLoss', 'Not available')
        if isinstance(packet_loss, (int, float)):
            packet_loss = round(packet_loss, 2)

        return {
            'ping_ms': round(data['ping']['latency'], 2),
            'jitter_ms': round(data['ping']['jitter'], 2),
            'download_mbps': round(download_mbps, 2),
            'upload_mbps': round(upload_mbps, 2),
            'packet_loss_pct': packet_loss,
            'server_name': data['server']['name'],
            'server_location': data['server']['location'],
            'server_id': data['server']['id'],
            'isp': data['isp'],
            'result_url': data['result']['url']
        }

    def _print_results(self, results):
        """
        Prints the formatted results to stdout.
        """
        mess = (
            "\n--- Speedtest Results ---",
            f"ISP:         {results['isp']}",
            f"Server:      {results['server_name']} ({results['server_location']}, "
            + f"ID: {results['server_id']})",
            f"Ping:        {results['ping_ms']} ms (Jitter: {results['jitter_ms']} ms)",
            f"Packet Loss: {results['packet_loss_pct']}%",
            f"Download:    {results['download_mbps']} Mbps",
            f"Upload:      {results['upload_mbps']} Mbps",
            f"Result URL:  {results['result_url']}"
        )
        print("\n".join(mess))


# --- Example Usage ---
if __name__ == "__main__":
    st = Speedtest()

    print("Fetching nearby servers...")
    servers = st.get_servers()

    if servers:
        print("\n--- Top 3 Nearest Servers ---")
        for srv in servers[:3]:
            print(f"[{srv['id']}] {srv['name']} - {srv['location']}")

        # Example of picking the specific ID of the first server found
        target_server_id = servers[0]['id']
        print(f"\nRunning speedtest against Server ID: {target_server_id}...")

        # Run the test against that specific server
        results = st.run(server_id=target_server_id)
