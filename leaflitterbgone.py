r"""leaflitterbgone
Usage: \leaflitterbgone
`\leaflitterbgone`: remove all leaf litter
"""

import math
import minescript as m
import random

from helper.click import left_click
from helper.delay import wait_tick


LEAF_LITTER_TYPE = "minecraft:leaf_litter"
FACING_NORTH = "facing=north"
FACING_SOUTH = "facing=south"
FACING_EAST = "facing=east"
FACING_WEST = "facing=west"
REACH = 4.5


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
    if (
        targ_block is None
        or targ_block is not None
        and not targ_block.type.startswith(LEAF_LITTER_TYPE)
    ):
        return
    if m.player_get_targeted_entity(REACH) is not None:
        return

    left_click()
    wait_tick()

    return


def get_next_idx(
    ll_pos: list[tuple[int, int, int]],
    x: int,
    y: int,
    z: int,
) -> int:

    next_pos = x - 1, y, z
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x, y, z - 1
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x + 1, y, z
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x, y, z + 1
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x - 1, y, z - 1
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x - 1, y, z + 1
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x + 1, y, z - 1
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)
    next_pos = x + 1, y, z + 1
    if next_pos in ll_pos:
        return ll_pos.index(next_pos)

    return -1


def main() -> None:
    while True:
        p_x, p_y, p_z = m.player_position()

        block_region = m.get_block_region(
            (
                math.floor(p_x - REACH),
                math.floor(p_y - REACH),
                math.floor(p_z - REACH),
            ),
            (
                math.floor(p_x + REACH),
                math.floor(p_y + REACH),
                math.floor(p_z + REACH),
            ),
        )

        # Iterate through region and find leaf litter to break
        leaf_litter_pos: list[tuple[int, int, int]] = []
        leaf_litter_block: list[str] = []
        for x in range(math.floor(p_x - REACH), math.floor(p_x + REACH + 1)):
            for y in range(
                math.floor(p_y - REACH), math.floor(p_y + REACH + 1)
            ):
                for z in range(
                    math.floor(p_z - REACH), math.floor(p_z + REACH + 1)
                ):
                    block: str = block_region.get_block(x, y, z)
                    if block is not None and block.startswith(LEAF_LITTER_TYPE):
                        leaf_litter_pos.append((x, y, z))
                        leaf_litter_block.append(block)

        next_idx = -1
        while len(leaf_litter_block) > 0:
            p_x, p_y, p_z = m.player_position()

            idx = (
                random.randint(0, len(leaf_litter_block) - 1)
                if next_idx == -1
                else next_idx
            )
            x, y, z = leaf_litter_pos[idx]

            break_leaf_litter(x, y, z, leaf_litter_block[idx])

            del leaf_litter_pos[idx]
            del leaf_litter_block[idx]

            next_idx = get_next_idx(leaf_litter_pos, x, y, z)


if __name__ == "__main__":
    main()
