import time

DELAY_MULT_LATENCY = 2
DELAY_MULT_TICK = 3


def wait_latency(latency: int) -> None:
    """Pauses script until server and client both caught up."""
    time.sleep((DELAY_MULT_LATENCY * latency + DELAY_MULT_TICK * 50) / 1000)


def get_latency(mc) -> int:
    """Gets player's ping."""
    conn = mc.getConnection()
    player = mc.player
    player_info = conn.getPlayerInfo(player.getUUID())
    return player_info.getLatency()
