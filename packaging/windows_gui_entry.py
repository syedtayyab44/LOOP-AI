# ruff: noqa: I001
import sys
from loop_ai.desktop import LoopDesktop, main


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        app = LoopDesktop()
        app.root.update_idletasks()
        app.root.destroy()
    else:
        main()
