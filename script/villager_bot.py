r"""villager_bot
Usage: \script/villager_bot <enchantment> <level> <axe_slot>
`\script/villager_bot minecraft:mending 1 2`: get mending (axe in slot 3)
`\script/villager_bot minecraft:sharpness 5 8`: get sharpness 5 (axe in slot 9)
"""

import java as j
import minescript as m
import sys
import time
from minescript_runtime import JavaException


MAX_SEARCH_DISTANCE = 5
VILLAGER_TYPE = "entity.minecraft.villager"
VILLAGER_EYE_HEIGHT = 1.62
DELAY_MULT_LATENCY = 2
DELAY_MULT_TICK = 3
VILLAGER_NOT_FOUND_MSG = "No villager found"
UI_NOT_OPENED_MSG = "Failed to open villager UI"
WRONG_TARGETED_BLOCK_MSG = "Start with a lectern targeted"
NO_LECTERN_TARGETED_MSG = "Lectern no longer targeted"
POLL_INTERVAL = 0.02
PROFESSION_NAME = "minecraft:librarian"
LECTERN_NAME = "minecraft:lectern"


class VillagerNotFoundError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class UINotOpenedError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class WrongTargetedBlockError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class LecternNotFountError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


EnchantmentHelper = j.JavaClass(
    "net.minecraft.world.item.enchantment.EnchantmentHelper"
)
Minecraft = j.JavaClass("net.minecraft.client.Minecraft")


def wait_latency(latency: int) -> None:
    """Pauses script until server and client both caught up."""
    time.sleep((DELAY_MULT_LATENCY * latency + DELAY_MULT_TICK * 50) / 1000)


def get_latency(mc) -> int:
    """Gets player's ping."""
    conn = mc.getConnection()
    player = mc.player
    player_info = conn.getPlayerInfo(player.getUUID())
    return player_info.getLatency()


def check_trades(mc, offers: list, enchantment: str, level: int) -> bool:
    """Checks if villager offers correct enchantment."""
    try:
        for offer in offers:
            result = offer.getResult()
            enchantments = EnchantmentHelper.getEnchantmentsForCrafting(result)
            for holder in enchantments.keySet():
                if (
                    holder.getRegisteredName() == enchantment
                    and enchantments.getLevel(holder) == level
                ):
                    return True

    finally:
        mc.player.closeContainer()

    return False


def break_block(x: int, y: int, z: int, slot: int) -> None:
    """Breaks block at (x, y, z) with tool."""
    m.player_inventory_select_slot(slot)
    start_block = m.getblock(x, y, z)
    try:
        m.player_press_attack(True)
        while m.getblock(x, y, z) == start_block:
            time.sleep(POLL_INTERVAL)
    finally:
        m.player_press_attack(False)


def find_lectern_in_hotbar(inventory: list) -> int:
    """Returns hotbar slot of lectern, or raises LecternNotFoundError if no
    lectern found.
    """
    for item_stack in inventory:
        if item_stack.item == LECTERN_NAME and item_stack.slot <= 8:
            return item_stack.slot
    raise LecternNotFountError("No lectern found in hotbar")


def wait_job() -> None:
    """Pauses script until villager gets job."""
    villager = m.entities(
        type=VILLAGER_TYPE,
        sort="nearest",
        max_distance=MAX_SEARCH_DISTANCE,
        nbt=True,
    )[0]
    while PROFESSION_NAME not in villager.nbt:
        time.sleep(POLL_INTERVAL)
        villager = m.entities(
            type=VILLAGER_TYPE,
            sort="nearest",
            max_distance=MAX_SEARCH_DISTANCE,
            nbt=True,
        )[0]


def main(enchantment: str, level: int, axe_slot: int) -> None:
    mc = Minecraft.getInstance()
    lectern = m.player_get_targeted_block()

    # 0. Initial checks
    ## 0.1 Check targeted block
    if not lectern.type.startswith(LECTERN_NAME):
        raise WrongTargetedBlockError(WRONG_TARGETED_BLOCK_MSG)

    ## 0.2 Check hotbar
    find_lectern_in_hotbar(m.player_inventory())

    successful = False

    while not successful:
        # 1. Get player ping
        latency = get_latency(mc)

        # 2. Break lectern
        ## 2.1 Look at where lectern is
        x, y, z = lectern.position
        m.player_look_at(x + 0.5, y + 0.25, z + 0.5)

        ## 2.2 Check if looking at lectern
        if not m.player_get_targeted_block().type.startswith(LECTERN_NAME):
            raise WrongTargetedBlockError(NO_LECTERN_TARGETED_MSG)

        ## 2.3 Break lectern
        break_block(x, y, z, axe_slot)

        ## 2.4 Wait for lectern to be picked up
        lectern_slot = -1
        while lectern_slot == -1:
            try:
                lectern_slot = find_lectern_in_hotbar(m.player_inventory())
            except LecternNotFountError:
                time.sleep(POLL_INTERVAL)

        # 3. Place lectern
        m.player_inventory_select_slot(lectern_slot)
        try:
            m.player_press_use(True)
        finally:
            m.player_press_use(False)

        # 4. Waits
        wait_latency(latency)
        wait_job()

        # 5. Open villager UI
        ## 5.1 Check if villager exists
        try:
            villager = m.entities(
                type=VILLAGER_TYPE,
                sort="nearest",
                max_distance=MAX_SEARCH_DISTANCE,
            )[0]
        except IndexError:
            raise VillagerNotFoundError(VILLAGER_NOT_FOUND_MSG)

        ## 5.2 Look at villager
        villager_x, villager_y, villager_z = villager.position
        m.player_look_at(
            villager_x, villager_y + VILLAGER_EYE_HEIGHT, villager_z
        )

        ## 5.3 Click at villager
        try:
            m.player_press_use(True)
        finally:
            m.player_press_use(False)

        ## 5.4 Wait for UI to open
        wait_latency(latency)

        # 6. Check trades
        ## 6.1 Check if UI actually opened
        try:
            offers = mc.player.containerMenu.getOffers()
        except JavaException:
            raise UINotOpenedError(UI_NOT_OPENED_MSG)

        ## 6.2 Check trades
        successful = check_trades(mc, offers, enchantment, level)

    # TODO: 7. Buy book when done

    # 8. Close game
    mc.stop()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
