import minescript as m


def left_click() -> None:
    try:
        m.player_press_attack(True)
    finally:
        m.player_press_attack(False)


def right_click() -> None:
    try:
        m.player_press_use(True)
    finally:
        m.player_press_use(False)
