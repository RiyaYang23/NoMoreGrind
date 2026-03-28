"""Production entry point for NoMoreGrind."""
from __future__ import annotations

from app_bootstrap import run_application


def main() -> None:
    run_application(debug_mode=False, time_scale=1)


if __name__ == '__main__':
    main()
