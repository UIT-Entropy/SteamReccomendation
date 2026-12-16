import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_COLLECTION_DIR = Path(__file__).resolve().parent
for path in [PROJECT_ROOT, DATA_COLLECTION_DIR]:
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from path_utils import ensure_data_layout
from research_pipeline import main as research_main


def main():
    research_main()

if __name__ == "__main__":
    main()
