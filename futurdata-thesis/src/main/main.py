"""Application entry point: canonical tree editor by default; legacy remains opt-in."""

import argparse
import tkinter as tk


def main(argv=None):
    parser = argparse.ArgumentParser(description="ARIADNE separation path tree editor")
    parser.add_argument(
        "--legacy", action="store_true", help="Open the legacy diagram editor"
    )
    parser.add_argument(
        "--example",
        choices=["cable", "synthetic"],
        help="Open the source UC1 cable tree or separate synthetic engineering validation",
    )
    args = parser.parse_args(argv)
    if args.legacy and args.example:
        parser.error("--example is available in the separation tree editor")
    root = tk.Tk()
    if args.legacy:
        from .controllers import AppController
        from .views import MainWindow

        controller = AppController()
        window = MainWindow(root, controller)
        controller.set_view(window)
        migration = controller.repository.get_migration_summary()
        if migration["unresolved"]:
            count = sum(migration["unresolved"].values())
            root.after_idle(
                lambda: window.show_info(
                    "Repository migration needs review",
                    f"{count} legacy records have unresolved ownership and were preserved separately. "
                    f"Details: migration_report and legacy_unresolved in {migration['repository_path']}",
                )
            )
    else:
        from .controllers.tree_controller import TreeController
        from .views.tree_window import TreeWindow

        tree = None
        if args.example:
            from .examples.engineering_examples import source_cable_tree, synthetic_tree

            tree = source_cable_tree() if args.example == "cable" else synthetic_tree()
        controller = TreeController(tree)
        window = TreeWindow(root, controller)
        controller.set_view(window)
        if tree is not None:
            root.after_idle(controller.layout)
    root.update_idletasks()
    width, height = root.winfo_width(), root.winfo_height()
    root.geometry(
        f"+{(root.winfo_screenwidth() - width) // 2}+{(root.winfo_screenheight() - height) // 2}"
    )
    root.mainloop()


if __name__ == "__main__":
    main()
