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



