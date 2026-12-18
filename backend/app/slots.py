from datetime import time

SLOTS: list[tuple[time, time]] = [(time(h, 0), time(h + 1, 0)) for h in range(8, 18)]
STATUS_CONFIRMED = "confirmed"