r"""leaflitterbgone
Usage: \leaflitterbgone
`\leaflitterbgone`: remove all leaf litter
"""

import minescript as m
import time
from math import floor

from helper.click import left_click
from helper.delay import wait_tick


LEAF_LITTER_TYPE = "minecraft:leaf_litter"
FACING_NORTH = "facing=north"
FACING_SOUTH = "facing=south"
FACING_EAST = "facing=east"
FACING_WEST = "facing=west"
REACH = 4.5
INTERVAL = 0.5


def break_leaf_litter(x: int, y: int, z: int, block: str) -> None:
    """Breaks leaf litter at (x, y, z) if possible."""

    # Look at leaf litter
    if FACING_NORTH in block:
        m.player_look_at(x + 0.25, y + 0.03125, z + 0.25)
    elif FACING_SOUTH in block:
        m.player_look_at(x + 0.75, y + 0.03125, z + 0.75)
    elif FACING_EAST in block:
        m.player_look_at(x + 0.75, y + 0.03125, z + 0.25)
    elif FACING_WEST in block:
        m.player_look_at(x + 0.25, y + 0.03125, z + 0.75)

    # Check if actually looking at leaf litter
    targ_block = m.player_get_targeted_block(REACH)
    if targ_block is not None and not targ_block.type.startswith(
        LEAF_LITTER_TYPE
    ):
        return
    if m.player_get_targeted_entity(REACH) is not None:
        return

    left_click()
    wait_tick()


def main() -> None:
    while True:
        p_yo, p_po = m.player_orientation()
        p_x, p_y, p_z = map(floor, m.player_position())

        block_region = m.get_block_region(
            (
                floor(p_x - REACH),
                floor(p_y - REACH),
                floor(p_z - REACH),
            ),
            (
                floor(p_x + REACH),
                floor(p_y + REACH),
                floor(p_z + REACH),
            ),
        )

        # Iterate through region and find leaf litter to break
        range_x = range(floor(p_x - REACH), floor(p_x + REACH + 1))
        range_y = range(floor(p_y - REACH), floor(p_y + REACH + 1))
        range_z = range(floor(p_z - REACH), floor(p_z + REACH + 1))
        for x in range_x:
            for y in range_y:
                for z in range_z:
                    block: str = block_region.get_block(x, y, z)
                    if block is not None and block.startswith(LEAF_LITTER_TYPE):
                        break_leaf_litter(x, y, z, block)

        m.player_set_orientation(p_yo, p_po)

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
