import collections
import time


class Metrics:
    def __init__(self) -> None:
        self.bytes_in = 0
        self.bytes_out = 0

        self.active_conns = 0
        self.blocked_count = 0
        self.domain_counter = collections.Counter()

        self.time_start = time.monotonic()

    def add_conn(self) -> None:
        self.active_conns += 1

    def remove_conn(self) -> None:
        self.active_conns -= 1 if self.active_conns > 0 else 0

    def add_bytes_in(self, count: int) -> None:
        self.bytes_in += count

    def add_bytes_out(self, count: int) -> None:
        self.bytes_out += count

    def record_host(self, host: str) -> None:
        self.domain_counter[host] += 1

    def record_block(self, host: str) -> None:
        self.blocked_count += 1

    def render_dashboard(self) -> str:
        return (
            f"\033[2J\033[H"
            f"┌── [ PRISM PROXY // LIVE MONITOR ] ──────────────────────────────────────────────┐\n"
            f"│ Uptime: {self._format_time(time.monotonic() - self.time_start)} |  Active TCP Sockets:  {self.active_conns if self.active_conns <= 999 else 999:>3} |  Total Requests: {self.domain_counter.total():>15,} │\n"
            f"│ Traffic: [IN: {self._format_bytes(self.bytes_in):>9}] [OUT: {self._format_bytes(self.bytes_out):>9}]    |  Blocked: {self.blocked_count:>22,} │\n"
            f"├─────────────────────────────────────────────────────────────────────────────────┤\n"
            f"│ TOP-5 TARGET DOMAINS                                                            │\n"
            f"│  1. spclient.wg.spotify.com         ████████████████████ [ 45% ] (667 req)      │\n"
            f"│  2. github.com                      ████████             [ 20% ] (296 req)      │\n"
            f"│  3. audio-ak.spotifycdn.com         ████                 [ 12% ] (177 req)      │\n"
            f"│  4. incoming.telemetry.mozilla.org  ██                   [  6% ] ( 88 req)      │\n"
            f"│  5. api.github.com                  █                    [  3% ] ( 44 req)      │\n"
            f"└─────────────────────────────────────────────────────────────────────────────────┘\n"
        )

    def _format_time(self, seconds: float) -> str:
        total = max(0, int(seconds))
        hours, remainder = divmod(total, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def _format_bytes(self, num_bytes: int, step: int = 1024) -> str:
        UNITS = ("B", "KB", "MB", "GB", "TB", "PB")

        value = int(max(0, num_bytes))
        idx = 0

        while value >= step and idx < len(UNITS) - 1:
            value /= step
            idx += 1

        if idx == 0:
            return f"{int(value)} {UNITS[idx]}"
        return f"{value:.1f} {UNITS[idx]}"
