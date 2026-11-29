import bundled   # must be imported first: it patches main and vision
import gui
import speed     # adds the time-control setting and picker (must come before run_app)

if __name__ == "__main__":
    gui.run_app()