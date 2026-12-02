#!/usr/bin/env python
import os
import runpy


def main():
    script_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "manipulation",
        "manipulation_adapter.py",
    )
    runpy.run_path(script_path, run_name="__main__")


if __name__ == "__main__":
    main()
