from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

TEST_PATH = ROOT / "tests"
TESTS_IMAGES = TEST_PATH / "images"
IMAGES_SET1 = TESTS_IMAGES / "test_set1"

IMAGES_SET2 = TESTS_IMAGES / "test_set2"
SET2_FOLDER = IMAGES_SET2 / "folder"
SET2_INPUTS = IMAGES_SET2 / "inputs"
