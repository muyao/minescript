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
    time.sleep((DELAY_MULT_LATENCY * latency + DELAY_MULT_TICK * 50) / 1000)


def open_ui() -> None:
    # Open villager UI
    try:
        villager = m.entities(
            type=VILLAGER_TYPE,
            sort="nearest",
            max_distance=MAX_SEARCH_DISTANCE,
        )[0]
    except IndexError:
        raise VillagerNotFoundError(VILLAGER_NOT_FOUND_MSG)

    villager_x, villager_y, villager_z = villager.position
    m.player_look_at(villager_x, villager_y + VILLAGER_EYE_HEIGHT, villager_z)
    try:
        m.player_press_use(True)
    finally:
        m.player_press_use(False)


def get_latency(mc) -> int:
    conn = mc.getConnection()
    player = mc.player
    player_info = conn.getPlayerInfo(player.getUUID())
    return player_info.getLatency()


def check_trades(mc, enchantment: str, level: int) -> bool:
    menu = mc.player.containerMenu

    try:
        offers = menu.getOffers()
    except JavaException:
        raise UINotOpenedError(UI_NOT_OPENED_MSG)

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
    m.player_inventory_select_slot(slot)
    start_block = m.getblock(x, y, z)
    try:
        m.player_press_attack(True)
        while m.getblock(x, y, z) == start_block:
            time.sleep(POLL_INTERVAL)
    finally:
        m.player_press_attack(False)


def place_lectern(slot: int) -> None:
    m.player_inventory_select_slot(slot)
    try:
        m.player_press_use(True)
    finally:
        m.player_press_use(False)


def find_lectern_in_inventory(inventory: list) -> int:
    for item_stack in inventory:
        if item_stack.item == LECTERN_NAME and item_stack.slot <= 8:
            return item_stack.slot
    raise LecternNotFountError("No lectern found in hotbar")


def wait_job() -> None:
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


def reroll_trades(
    mc,
    lectern_pos: tuple[int, int, int],
    axe_slot: int,
) -> None:
    x, y, z = lectern_pos
    m.player_look_at(x + 0.5, y + 0.25, z + 0.5)
    if not m.player_get_targeted_block().type.startswith(LECTERN_NAME):
        raise WrongTargetedBlockError(NO_LECTERN_TARGETED_MSG)

    break_block(x, y, z, axe_slot)

    lectern_slot = -1
    while lectern_slot == -1:
        try:
            lectern_slot = find_lectern_in_inventory(m.player_inventory())
        except LecternNotFountError:
            time.sleep(POLL_INTERVAL)

    place_lectern(lectern_slot)


def main(enchantment: str, level: int, axe_slot: int) -> None:
    mc = Minecraft.getInstance()

    lectern = m.player_get_targeted_block()
    if not lectern.type.startswith(LECTERN_NAME):
        raise WrongTargetedBlockError(WRONG_TARGETED_BLOCK_MSG)

    find_lectern_in_inventory(m.player_inventory())  # Initial check

    successful = False

    while not successful:
        latency = get_latency(mc)  # Player ping

        reroll_trades(mc, lectern.position, axe_slot)
        wait_latency(latency)
        wait_job()
        open_ui()
        wait_latency(latency)
        successful = check_trades(mc, enchantment, level)

    mc.stop()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
