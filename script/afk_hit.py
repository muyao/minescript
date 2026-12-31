r"""afk_hit
Usage: \script/afk_hit <attack_speed>
`\script/afk_hit 1.6`: swings at sword attack speed.
"""

import java as j
import sys
import time

from helper.delay import wait_latency, get_latency
from helper.click import left_click


def main() -> None:
    try:
        interval = 1 / float(sys.argv[1])
    except ValueError:
        raise ValueError("Run \\help script/afk_hit")
    except ZeroDivisionError:
        raise ValueError("Run \\help script/afk_hit")

    Minecraft = j.JavaClass("net.minecraft.client.Minecraft")
    mc = Minecraft.getInstance()

    while True:
        left_click()
        time.sleep(interval)
        wait_latency(get_latency(mc))


if __name__ == "__main__":
    main()
