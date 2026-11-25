"""Run Mario Kart keyboard tests one action at a time."""

import test_function as game


ACTIONS = {
    "2": game.select_single_player,
    "4": game.confirm,
    "5": game.cancel,
    "6": game.accelerate,
    "7": game.turn_left,
    "8": game.turn_right,
    "9": game.brake,
    "10": game.reverse,
    "11": game.jump,
    "12": game.drift_left,
    "13": game.drift_right,
    "15": game.use_item,
    "16": game.use_item_backward,
    "17": game.use_item_forward,
    "18": game.horn,
    "19": game.pause,
}


def ask_seconds():
    answer = input("Hold time in seconds [0.2]: ").strip()
    return float(answer) if answer else 0.2


def main():
    print("Mario Kart: Super Circuit - keyboard tests")
    print("Open the game first, then choose one test at a time.")
    print("After each action, watch mGBA and click this terminal for the next choice.")

    while True:
        print("""
            1  Open game                 11  Jump
            2  Select Single Player     12  Drift left
            3  Move menu cursor         13  Drift right
            4  Confirm                  14  Spin turn
            5  Cancel                   15  Use item
            6  Accelerate               16  Use item backward
            7  Turn left                17  Use item forward
            8  Turn right               18  Horn
            9  Brake                    19  Pause / resume
            10  Reverse                  20  Custom button combination
            q  Quit
            """)
        choice = input("Choose a test: ").strip().lower()

        if choice == "q":
            break
        elif choice == "1":
            game.select_game()
        elif choice == "3":
            direction = input("Direction (up/down/left/right): ").strip().lower()
            steps = int(input("Number of steps: "))
            game.menu_move(direction, steps, seconds=ask_seconds())
        elif choice == "14":
            direction = input("Spin direction (left/right): ").strip().lower()
            game.spin_turn(direction, seconds=ask_seconds())
        elif choice == "20":
            buttons = input("GBA buttons separated by spaces (e.g. a left): ").strip().lower().split()
            game.press_buttons(*buttons, seconds=ask_seconds())
        elif choice in ACTIONS:
            ACTIONS[choice](seconds=ask_seconds())
        else:
            print("Unknown choice.")
            continue

        print("Input sent. Check the game screen for the result.")


if __name__ == "__main__":
    main()
