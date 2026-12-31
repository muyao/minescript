r"""afk_hit
Usage: \script/autoclicker <left|right> <cps> [wait_latency?=false]
`\script/autoclicker left 1.6`: swings at sword attack speed.
"""

import java as j
import sys
import time

from helper.delay import wait_latency, get_latency
from helper.click import left_click, right_click


def main() -> None:
    try:
        if sys.argv[1] == "left":

            def action():
                left_click()
        elif sys.argv[1] == "right":

            def action():
                right_click()
        else:
            raise ValueError()
        interval = 1 / float(sys.argv[2])
    except ValueError:
        raise ValueError("Run \\help script/afk_hit")
    except ZeroDivisionError:
        raise ValueError("Run \\help script/afk_hit")

    try:
        should_wait = bool(sys.argv[3])
    except IndexError:
        should_wait = False
    except ValueError:
        raise ValueError("Run \\help script/afk_hit")

    Minecraft = j.JavaClass("net.minecraft.client.Minecraft")
    mc = Minecraft.getInstance()

    while True:
        action()
        time.sleep(interval)
        if should_wait:
            wait_latency(get_latency(mc))


if __name__ == "__main__":
    main()
