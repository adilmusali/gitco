"""Tests for GitCo backup module."""

from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.backup import BackupManager, BackupMetadata


class TestBackupMetadata:
    """Test BackupMetadata class."""

    def test_backup_metadata_creation_minimal(self) -> None:
        """Test creating BackupMetadata with minimal data."""
        from datetime import datetime
        
        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=0,
        )
        assert metadata.backup_id == "test-123"
        assert len(metadata.repositories) == 1
        assert metadata.size_bytes == 0

    def test_backup_metadata_creation_full(self) -> None:
        """Test creating BackupMetadata with all fields."""
        from datetime import datetime
        
        metadata = BackupMetadata(
            backup_id="test-456",
            timestamp=datetime.now(),
            repositories=["/path/to/repo1", "/path/to/repo2"],
            config_included=True,
            backup_type="full",
            size_bytes=1024,
            description="Test backup",
        )
        assert metadata.size_bytes == 1024
        assert metadata.backup_type == "full"
        assert metadata.description == "Test backup"

    def test_backup_metadata_to_dict(self) -> None:
        """Test converting BackupMetadata to dictionary."""
        from datetime import datetime
        
        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=0,
        )
        data = metadata.to_dict()
        assert data["backup_id"] == "test-123"
        assert "repositories" in data

    def test_backup_metadata_from_dict(self) -> None:
        """Test creating BackupMetadata from dictionary."""
        from datetime import datetime
        
        data = {
            "backup_id": "test-123",
            "timestamp": datetime.now().isoformat(),
            "repositories": ["/path/to/repo"],
            "config_included": False,
            "backup_type": "full",
            "size_bytes": 0,
        }
        metadata = BackupMetadata.from_dict(data)
        assert metadata.backup_id == "test-123"
        assert len(metadata.repositories) == 1


class TestBackupManager:
    """Test BackupManager class."""

    def test_initialization_default(self) -> None:
        """Test initializing BackupManager with default directory."""
        manager = BackupManager()
        assert manager.backup_dir.exists()

    def test_initialization_custom_dir(self, tmp_path) -> None:
        """Test initializing BackupManager with custom directory."""
        backup_dir = str(tmp_path / "backups")
        manager = BackupManager(backup_dir=backup_dir)
        assert manager.backup_dir == tmp_path / "backups"

    def test_generate_backup_id(self, tmp_path) -> None:
        """Test generating backup ID."""
        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        backup_id = manager._generate_backup_id()
        assert backup_id.startswith("gitco_backup_")
        assert len(backup_id) > len("gitco_backup_")

    def test_load_metadata_nonexistent(self, tmp_path) -> None:
        """Test loading metadata when file doesn't exist."""
        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        assert manager.backups == {}

    def test_save_and_load_metadata(self, tmp_path) -> None:
        """Test saving and loading metadata."""
        from datetime import datetime

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=1024,
        )
        manager.backups["test-123"] = metadata
        manager._save_metadata()

        # Create new manager to test loading
        manager2 = BackupManager(backup_dir=str(tmp_path / "backups"))
        assert "test-123" in manager2.backups
        assert manager2.backups["test-123"].backup_id == "test-123"

    def test_list_backups(self, tmp_path) -> None:
        """Test listing backups."""
        from datetime import datetime

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        metadata1 = BackupMetadata(
            backup_id="test-1",
            timestamp=datetime.now(),
            repositories=["/path/to/repo1"],
            config_included=False,
            backup_type="full",
            size_bytes=1024,
        )
        metadata2 = BackupMetadata(
            backup_id="test-2",
            timestamp=datetime.now(),
            repositories=["/path/to/repo2"],
            config_included=True,
            backup_type="incremental",
            size_bytes=2048,
        )
        manager.backups["test-1"] = metadata1
        manager.backups["test-2"] = metadata2

        backups = manager.list_backups()
        assert len(backups) == 2

    def test_get_backup_info(self, tmp_path) -> None:
        """Test getting backup info."""
        from datetime import datetime

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=1024,
        )
        manager.backups["test-123"] = metadata

        info = manager.get_backup_info("test-123")
        assert info is not None
        assert info.backup_id == "test-123"

        info_nonexistent = manager.get_backup_info("nonexistent")
        assert info_nonexistent is None

    def test_delete_backup(self, tmp_path) -> None:
        """Test deleting backup."""
        from datetime import datetime
        from pathlib import Path

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=1024,
        )
        manager.backups["test-123"] = metadata

        # Create a fake backup file
        backup_file = manager.backup_dir / "test-123.zip"
        backup_file.write_text("fake backup")

        result = manager.delete_backup("test-123")
        assert result is True
        assert "test-123" not in manager.backups
        assert not backup_file.exists()

        # Try to delete non-existent backup
        result2 = manager.delete_backup("nonexistent")
        assert result2 is False

    def test_create_backup_config_only(self, tmp_path) -> None:
        """Test creating config-only backup."""
        config_path = tmp_path / "config.yml"
        config_path.write_text("repositories: []")

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        backup_path, metadata = manager.create_backup(
            repositories=[],
            config_path=str(config_path),
            backup_type="config-only",
        )

        assert backup_path is not None
        assert metadata.backup_type == "config-only"
        assert metadata.config_included is True
        assert Path(backup_path).exists()

    def test_create_backup_no_valid_repos(self, tmp_path) -> None:
        """Test creating backup with no valid repositories."""
        manager = BackupManager(backup_dir=str(tmp_path / "backups"))

        from gitco.utils.exception import BackupError

        with pytest.raises(BackupError, match="No valid repositories found"):
            manager.create_backup(
                repositories=["/nonexistent/path"],
                backup_type="full",
            )

    def test_validate_backup_nonexistent(self, tmp_path) -> None:
        """Test validating non-existent backup."""
        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        result = manager.validate_backup("nonexistent")
        assert result["valid"] is False
        assert "not found" in result["error"].lower()

    def test_validate_backup_missing_file(self, tmp_path) -> None:
        """Test validating backup with missing file."""
        from datetime import datetime

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))
        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=1024,
        )
        manager.backups["test-123"] = metadata

        result = manager.validate_backup("test-123")
        assert result["valid"] is False
        assert "file not found" in result["error"].lower()

    def test_cleanup_old_backups(self, tmp_path) -> None:
        """Test cleaning up old backups."""
        from datetime import datetime, timedelta

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))

        # Create multiple backups with different timestamps
        now = datetime.now()
        for i in range(10):
            metadata = BackupMetadata(
                backup_id=f"test-{i}",
                timestamp=now - timedelta(hours=i),
                repositories=["/path/to/repo"],
                config_included=False,
                backup_type="full",
                size_bytes=1024,
            )
            manager.backups[f"test-{i}"] = metadata

        deleted_count = manager.cleanup_old_backups(keep_count=5)
        assert deleted_count == 5
        assert len(manager.backups) == 5

    def test_cleanup_old_backups_no_cleanup_needed(self, tmp_path) -> None:
        """Test cleanup when no cleanup is needed."""
        from datetime import datetime

        manager = BackupManager(backup_dir=str(tmp_path / "backups"))

        # Create fewer backups than keep_count
        for i in range(3):
            metadata = BackupMetadata(
                backup_id=f"test-{i}",
                timestamp=datetime.now(),
                repositories=["/path/to/repo"],
                config_included=False,
                backup_type="full",
                size_bytes=1024,
            )
            manager.backups[f"test-{i}"] = metadata

        deleted_count = manager.cleanup_old_backups(keep_count=5)
        assert deleted_count == 0
        assert len(manager.backups) == 3

    @patch("gitco.libs.backup.print_backup_list")
    def test_print_backup_list_function(self, mock_print, tmp_path) -> None:
        """Test print_backup_list function."""
        from datetime import datetime
        from gitco.libs.backup import print_backup_list

        metadata = BackupMetadata(
            backup_id="test-123",
            timestamp=datetime.now(),
            repositories=["/path/to/repo"],
            config_included=False,
            backup_type="full",
            size_bytes=1024,
        )

        # This will call console.print internally, which we can't easily test
        # So we just verify it doesn't crash
        print_backup_list([metadata])
        # If we get here, it didn't crash

    def test_print_backup_list_empty(self) -> None:
        """Test print_backup_list with empty list."""
        from gitco.libs.backup import print_backup_list

        print_backup_list([])
        # Should not crash

