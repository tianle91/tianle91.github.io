"""Capture both review viewports with the shared chart browser checks."""
from pathlib import Path
from staticsites.snapshots import Snapshotter

SNAPSHOT = Snapshotter(Path(__file__).resolve().parent.parent, kind='chart')
if __name__ == '__main__':
    SNAPSHOT.main()
