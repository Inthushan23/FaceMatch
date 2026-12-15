from unittest.mock import Mock

import pytest

from src.facematch.domain import folder_manager


@pytest.fixture
def manager(monkeypatch):
    mock_client = Mock()
    monkeypatch.setattr(folder_manager, "client", mock_client)
    return folder_manager.FolderManager(), mock_client


def test_create_folder_adds_filter_by_image(monkeypatch, manager):
    folder_manager_instance, _ = manager
    filter_by_image = Mock()
    filter_by_image_class = Mock(return_value=filter_by_image)
    monkeypatch.setattr(folder_manager, "FilterByImage", filter_by_image_class)

    created = folder_manager_instance.create_folder("family", "/images/family")

    assert created is True
    filter_by_image_class.assert_called_once_with(
        folder_name="family", images_path="/images/family"
    )
    assert folder_manager_instance.get_folder("family") is filter_by_image


def test_create_folder_rejects_duplicate_name(monkeypatch, manager):
    folder_manager_instance, _ = manager
    filter_by_image_class = Mock()
    monkeypatch.setattr(folder_manager, "FilterByImage", filter_by_image_class)
    folder_manager_instance._folders["family"] = Mock()

    created = folder_manager_instance.create_folder("family", "/images/family")

    assert created is False
    filter_by_image_class.assert_not_called()


def test_get_folder_returns_none_for_unknown_name(manager):
    folder_manager_instance, _ = manager

    assert folder_manager_instance.get_folder("unknown") is None


def test_delete_folder_removes_folder_and_collection(monkeypatch, manager):
    folder_manager_instance, mock_client = manager
    filter_by_image = Mock()
    folder_manager_instance._folders["family"] = filter_by_image

    deleted = folder_manager_instance.delete_folder("family")

    assert deleted is True
    mock_client.delete_collection.assert_called_once_with("faces_family")
    assert folder_manager_instance.get_folder("family") is None


def test_delete_folder_returns_false_for_unknown_name(manager):
    folder_manager_instance, mock_client = manager

    deleted = folder_manager_instance.delete_folder("unknown")

    assert deleted is False
    mock_client.delete_collection.assert_not_called()


def test_list_folders_returns_registered_names(manager):
    folder_manager_instance, _ = manager
    folder_manager_instance._folders.update({"family": Mock(), "friends": Mock()})

    assert folder_manager_instance.list_folders() == ["family", "friends"]


def test_get_folder_manager_returns_singleton(monkeypatch):
    monkeypatch.setattr(folder_manager, "_folder_manager", None)
    manager_class = Mock(return_value=Mock())
    monkeypatch.setattr(folder_manager, "FolderManager", manager_class)

    first = folder_manager.get_folder_manager()
    second = folder_manager.get_folder_manager()

    assert first is second
    manager_class.assert_called_once_with()
