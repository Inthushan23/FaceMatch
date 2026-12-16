import os

import pytest

from src.facematch.domain.filtering import FilterByImage
from tests.config import IMAGES_SET1, SET2_FOLDER, SET2_INPUTS


class TestFilterByImage:
    @pytest.fixture
    def filter_by_image(self):
        return FilterByImage(folder_name="test", images_path=IMAGES_SET1)

    @pytest.fixture
    def images_set1(self):
        return [os.path.join(IMAGES_SET1, path) for path in os.listdir(IMAGES_SET1)]

    @pytest.fixture
    def filter_by_image_set2(self):
        return FilterByImage(folder_name="test_set2", images_path=SET2_FOLDER)

    def test_prediction_not_none(
        self, filter_by_image: FilterByImage, images_set1: list
    ):
        for path in images_set1:
            result = filter_by_image.prediction(image_path=path)

            assert result is not None

    def test_union_set1_returns_all_images(
        self, filter_by_image: FilterByImage, images_set1: list
    ):
        assert filter_by_image.filter_union(*images_set1) == set(images_set1)

    def test_intersection_set1_returns_no_images(
        self, filter_by_image: FilterByImage, images_set1: list
    ):
        assert filter_by_image.filter_intersection(*images_set1) == []

    @pytest.mark.parametrize(
        ("input_name", "expected_names"),
        [
            ("hikaru-input.jpg", {"hikaru-face.jpg", "maxnus-hikaru-face.jpg"}),
            ("magnus-input.jpg", {"magnus-face.jpg", "maxnus-hikaru-face.jpg"}),
        ],
    )
    def test_filter_set2_for_each_input(
        self,
        filter_by_image_set2: FilterByImage,
        input_name: str,
        expected_names: set[str],
    ):
        input_path = os.path.join(SET2_INPUTS, input_name)

        assert filter_by_image_set2.filter_union(input_path) == {
            os.path.join(SET2_FOLDER, name) for name in expected_names
        }

    def test_union_set2_returns_all_images(self, filter_by_image_set2: FilterByImage):
        input_paths = [
            os.path.join(SET2_INPUTS, name)
            for name in ("hikaru-input.jpg", "magnus-input.jpg")
        ]

        assert filter_by_image_set2.filter_union(*input_paths) == {
            os.path.join(SET2_FOLDER, name)
            for name in (
                "hikaru-face.jpg",
                "magnus-face.jpg",
                "maxnus-hikaru-face.jpg",
            )
        }

    def test_intersection_set2_returns_shared_image(
        self, filter_by_image_set2: FilterByImage
    ):
        input_paths = [
            os.path.join(SET2_INPUTS, name)
            for name in ("hikaru-input.jpg", "magnus-input.jpg")
        ]

        assert filter_by_image_set2.filter_intersection(*input_paths) == [
            os.path.join(SET2_FOLDER, "maxnus-hikaru-face.jpg")
        ]
