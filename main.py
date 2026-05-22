"""Entry point for Virtual Drums."""
from virtual_drums.app import VirtualDrumsApp


def main() -> None:
    """Create and start the Virtual Drums application."""
    app = VirtualDrumsApp()
    app.run()


if __name__ == "__main__":
    main()
