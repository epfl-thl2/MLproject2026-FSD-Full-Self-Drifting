"""Manually check the environment while watching the mGBA game screen."""

from enviroment import HOLD_ACTIONS, TAP_ACTIONS, MarioKartEnvironment


def choose_action(names):
    names = list(names)
    for number, name in enumerate(names):
        print(number, name)
    return names[int(input("Action number: "))]


def ask_seconds():
    answer = input("Hold time in seconds [0.2]: ").strip()
    return float(answer) if answer else 0.2


def main():
    game = MarioKartEnvironment()
    print("Test MarioKartEnvironment with the visible mGBA window.")
    print("After each action, click this terminal again to continue.")

    while True:
        print("""
1  Open game
2  Restart current race (pause menu: TRY AGAIN)
3  Tap a menu or one-shot action
4  Move the menu cursor
5  Hold a driving action
6  Step with an indexed racing action
7  Show racing action indices
8  Check the hidden-window limitation
9  Start Time Trial with character k and track m
q  Quit
""")
        choice = input("Choose a test: ").strip().lower()

        if choice == "q":
            break

        try:
            if choice == "1":
                game.open_game()
                print("Check that Mario Kart opened in mGBA.")
            elif choice == "2":
                print("Run this test during a Time Trial race.")
                answer = input("Pause menu already open with CONTINUE selected? [y/N]: ").strip().lower()
                game.reset_via_menu(paused=answer == "y")
                print("Check mGBA: did the same character and track restart at lap 1?")
                result = input("Did reset work? [y/n]: ").strip().lower()
                print("Reset confirmed by user." if result == "y" else "Reset was not confirmed.")
            elif choice == "3":
                action = choose_action(TAP_ACTIONS)
                game.tap(action)
                print("Check the result of:", action)
            elif choice == "4":
                direction = input("Direction (up/down/left/right): ").strip().lower()
                steps = int(input("Number of taps: "))
                game.tap("menu_move", direction=direction, steps=steps)
                print("Check that the menu cursor moved", steps, "time(s).")
            elif choice == "5":
                action = choose_action(("coast", *HOLD_ACTIONS, "spin_turn"))
                direction = None
                if action == "spin_turn":
                    direction = input("Direction (left/right): ").strip().lower()
                game.hold(action, seconds=ask_seconds(), direction=direction)
                print("Check the result of:", action)
            elif choice == "6":
                for index, action in enumerate(game.RACE_ACTIONS):
                    print(index, action)
                index = int(input("Action index: "))
                game.hold(game.RACE_ACTIONS[index], seconds=ask_seconds())
                print("Check the result of:", game.RACE_ACTIONS[index])
            elif choice == "7":
                print("Action count:", game.action_count)
                for index, action in enumerate(game.RACE_ACTIONS):
                    print(index, action)
            elif choice == "8":
                try:
                    MarioKartEnvironment(show_window=False).reset_via_menu()
                except NotImplementedError as error:
                    print("Expected limitation:", error)
            elif choice == "9":
                print("Open the ROM in mGBA first. This test reboots the game.")
                print("Character numbers:")
                for number, name in enumerate(game.CHARACTERS, start=1):
                    print(number, name)
                print("GBA track numbers (17-20 require the Special Cup):")
                for number, name in enumerate(game.TRACKS, start=1):
                    print(number, name)
                print("Wait for the opening animation and menu selections to finish.")
                game.start_time_trial()
                answer = input("Did it enter the requested Time Trial race? [y/n]: ").strip().lower()
                print("Time Trial confirmed by user." if answer == "y" else "Time Trial was not confirmed. Note the current game screen.")
            else:
                print("Unknown choice.")
        except Exception as error:
            print("Test failed:", error)


if __name__ == "__main__":
    main()
