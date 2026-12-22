"""Capture the standalone dashboard at desktop and mobile sizes."""
from pathlib import Path

from staticsites.snapshots import Snapshotter

SNAPSHOT = Snapshotter(Path(__file__).resolve().parent.parent, kind='chart', expected_plots=3)

if __name__ == '__main__':
    SNAPSHOT.main()
