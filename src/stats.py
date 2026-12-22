import collections
import time


class Metrics:
    def __init__(self) -> None:
        self.bytes_in = 0
        self.bytes_out = 0

        self.active_conns = 0
        self.blocked_count = 0
        self.domain_counter = collections.Counter()
        self.domain_bandwidth = collections.defaultdict(int)

        self.time_start = time.monotonic()

    def add_bytes_in(self, count: int) -> None:
        self.bytes_in += count

    def add_bytes_out(self, count: int) -> None:
        self.bytes_out += count

    def record_host(self, host: str) -> None:
        self.domain_counter[host] += 1

    def record_bandwidth(self, host: str, count: int) -> None:
        self.domain_bandwidth[host] += count

    def record_block(self, host: str) -> None:
        self.blocked_count += 1

    def render_dashboard(self) -> str:
        return (
            f"\033[2J\033[H"
            f"┌── [ PRISM PROXY // LIVE MONITOR ] ──────────────────────────────────────────────┐\n"
            f"│ Uptime: {self._format_time(time.monotonic() - self.time_start)} |  Active TCP Sockets:  {self.active_conns if self.active_conns <= 999 else 999:>3} |  Total Requests: {self.domain_counter.total():>15,} │\n"
            f"│ Traffic: [IN: {self._format_bytes(self.bytes_in):>9}] [OUT: {self._format_bytes(self.bytes_out):>9}]    |  Blocked: {self.blocked_count:>22,} │\n"
            f"├─────────────────────────────────────────────────────────────────────────────────┤\n"
            f"│ TOP-15 TARGET DOMAINS (by Connections)                                          │\n"
            f"│                                                                                 │\n"
            f"{self._format_top_domains(15)}"
            f"└─────────────────────────────────────────────────────────────────────────────────┘\n"
            f"Ctrl + C to stop...\n"
        )

    def _format_progress_bar(self, value: int, total: int, width: int) -> str:
        if total == 0:
            pct = 0.0
            filled = 0
        else:
            ratio = value / total
            pct = ratio * 100
            filled = int(round(width * ratio))
            filled = max(0, min(width, filled))

        empty = width - filled
        bar_str = "█" * filled + "░" * empty

        return bar_str

    def _format_top_domains(self, n: int) -> str:
        res = []
        top = self.domain_counter.most_common(n)

        if not top:
            return f"│ Nothing...                                                                      │\n"

        max_bytes = max(self.domain_bandwidth[host] for host, _ in top)

        i = 1
        for host, req in top:
            bar = self._format_progress_bar(self.domain_bandwidth[host], max_bytes, 15)
            s = f"│ {i:>2}. {host:<31.31} {bar} [ {self._format_bytes(self.domain_bandwidth[host]):>8.8} ] ({req:>3} conns)    │\n"
            i += 1
            res.append(s)

        return "".join(res)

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
