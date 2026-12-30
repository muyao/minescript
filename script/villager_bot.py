r"""villager_bot
Usage: \script/villager_bot <axe_slot> <enchantment1> <level1 [enchantment2]
[level2 [...] [...]]>
`\script/villager_bot 2 minecraft:mending 1`: get mending (axe in slot 3)
`\script/villager_bot 8 minecraft:sharpness 5 minecraft:smite 5`: get sharpness
5 or smite 5 (axe in slot 9)
"""

import datetime
import java as j
import math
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
TRADE_UNAVAILABLE_MSG = "Could not buy offer (invalid index or out of stock)"
POLL_INTERVAL = 0.02
PROFESSION_NAME = "minecraft:librarian"
LECTERN_NAME = "minecraft:lectern"
RESULT_SLOT = 2


class VillagerNotFoundError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class UINotOpenedError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class WrongTargetedBlockError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


class LecternNotFoundError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)


EnchantmentHelper = j.JavaClass(
    "net.minecraft.world.item.enchantment.EnchantmentHelper"
)
Minecraft = j.JavaClass("net.minecraft.client.Minecraft")
SelectTradePacket = j.JavaClass(
    "net.minecraft.network.protocol.game.ServerboundSelectTradePacket"
)

# Minecraft 26.1+ uses ContainerInput; 1.21.x uses ClickType
try:
    ContainerInput = j.JavaClass("net.minecraft.world.inventory.ContainerInput")
    ClickType = None
except JavaException:
    ContainerInput = None
    ClickType = j.JavaClass("net.minecraft.world.inventory.ClickType")


def wait_latency(latency: int) -> None:
    """Pauses script until server and client both caught up."""
    time.sleep((DELAY_MULT_LATENCY * latency + DELAY_MULT_TICK * 50) / 1000)


def get_latency(mc) -> int:
    """Gets player's ping."""
    conn = mc.getConnection()
    player = mc.player
    player_info = conn.getPlayerInfo(player.getUUID())
    return player_info.getLatency()


def is_right_enchantment(holder, enchs, wanted: list[tuple[str, int]]):
    for ench, lvl in wanted:
        if holder.getRegisteredName() == ench and enchs.getLevel(holder) == lvl:
            return True
    return False


def check_trades(
    mc,
    offers: list,
    wanted: list[tuple[str, int]],
) -> int:
    """
    Checks if villager offers correct enchantment.
    Returns matching trade index, or -1 if not found (and closes the UI).
    """
    found = False
    try:
        for index, offer in enumerate(offers):
            result = offer.getResult()
            enchantments = EnchantmentHelper.getEnchantmentsForCrafting(result)
            for holder in enchantments.keySet():
                if is_right_enchantment(holder, enchantments, wanted):
                    found = True
                    return index
    finally:
        if not found:
            mc.player.closeContainer()

    return -1


def buy_offer(mc, trade_idx: int, latency: int) -> bool:
    """Selects the matching offer, buys it, and closes UI."""
    player = mc.player
    conn = mc.getConnection()
    menu = player.containerMenu
    offers = menu.getOffers()

    try:
        if trade_idx < 0 or trade_idx >= offers.size():
            return False
        if offers.get(trade_idx).isOutOfStock():
            return False

        # Select the offer (same sequence as MerchantScreen)
        menu.setSelectionHint(trade_idx)
        menu.tryMoveItems(trade_idx)
        conn.send(SelectTradePacket(trade_idx))

        # Shift-click the result slot (slot 2) into the inventory
        if ContainerInput is not None:
            mc.gameMode.handleContainerInput(
                menu.containerId,
                RESULT_SLOT,
                0,
                ContainerInput.QUICK_MOVE,
                player,
            )
        else:
            assert ClickType is not None, (
                "If you see this message then something has gone terribly "
                "wrong."
            )

            mc.gameMode.handleInventoryMouseClick(
                menu.containerId,
                RESULT_SLOT,
                0,
                ClickType.QUICK_MOVE,
                player,
            )

        wait_latency(latency)
        return True
    finally:
        player.closeContainer()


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
    """
    Returns hotbar slot of lectern, or raises LecternNotFoundError if no
    lectern found."""
    for item_stack in inventory:
        if item_stack.item == LECTERN_NAME and item_stack.slot <= 8:
            return item_stack.slot
    raise LecternNotFoundError("No lectern found in hotbar")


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


def main() -> None:
    start_time = time.monotonic()

    mc = Minecraft.getInstance()
    lectern = m.player_get_targeted_block()

    try:
        axe_slot = int(sys.argv[1])
        wanted_enchantments = sys.argv[2 : len(sys.argv)]
        wanted_enchantments = [
            (p[0], int(p[1]))
            for p in list(zip(*[iter(wanted_enchantments)] * 2))
        ]  # ["a", "1", "b", "2"] -> [("a", 1), ("b", 2)]
    except IndexError:
        raise ValueError("Run \\help script/villager_bot")
    except ValueError:
        raise ValueError("Run \\help script/villager_bot")

    # 1. Initial checks
    ## 1.1 Check targeted block
    if not lectern.type.startswith(LECTERN_NAME):
        raise WrongTargetedBlockError(WRONG_TARGETED_BLOCK_MSG)

    ## 1.2 Check hotbar
    find_lectern_in_hotbar(m.player_inventory())

    trade_index = -1
    latency = 0

    while trade_index == -1:
        # 2. Get player ping
        latency = get_latency(mc)

        # 3. Break lectern
        ## 3.1 Look at where lectern is
        x, y, z = lectern.position
        m.player_look_at(x + 0.5, y + 0.25, z + 0.5)

        ## 3.2 Check if looking at lectern
        if not m.player_get_targeted_block().type.startswith(LECTERN_NAME):
            raise WrongTargetedBlockError(NO_LECTERN_TARGETED_MSG)

        ## 3.3 Break lectern
        break_block(x, y, z, axe_slot)

        ## 3.4 Wait for lectern to be picked up
        lectern_slot = -1
        while lectern_slot == -1:
            try:
                lectern_slot = find_lectern_in_hotbar(m.player_inventory())
            except LecternNotFoundError:
                time.sleep(POLL_INTERVAL)

        # 4. Place lectern
        m.player_inventory_select_slot(lectern_slot)
        try:
            m.player_press_use(True)
        finally:
            m.player_press_use(False)

        # 5. Waits
        wait_latency(latency)
        wait_job()

        # 6. Open villager UI
        ## 6.1 Check if villager exists
        try:
            villager = m.entities(
                type=VILLAGER_TYPE,
                sort="nearest",
                max_distance=MAX_SEARCH_DISTANCE,
            )[0]
        except IndexError:
            raise VillagerNotFoundError(VILLAGER_NOT_FOUND_MSG)

        ## 6.2 Look at villager
        villager_x, villager_y, villager_z = villager.position
        m.player_look_at(
            villager_x, villager_y + VILLAGER_EYE_HEIGHT, villager_z
        )

        ## 6.3 Click at villager
        try:
            m.player_press_use(True)
        finally:
            m.player_press_use(False)

        ## 6.4 Wait for UI to open
        wait_latency(latency)

        # 7. Check trades
        ## 7.1 Check if UI actually opened
        try:
            offers = mc.player.containerMenu.getOffers()
        except JavaException:
            raise UINotOpenedError(UI_NOT_OPENED_MSG)

        ## 7.2 Check trades
        trade_index = check_trades(mc, offers, wanted_enchantments)

    # 8. Buy book when done
    if not buy_offer(mc, trade_index, latency):
        print(TRADE_UNAVAILABLE_MSG)

    # 9. Close game
    m.log(
        f"Finished after {
            datetime.timedelta(
                seconds=math.floor(time.monotonic() - start_time)
            )
        }"
    )
    mc.stop()


if __name__ == "__main__":
    main()
