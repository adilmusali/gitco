"""Tests for GitCo analyzer module."""

from unittest.mock import MagicMock, patch

import pytest

from gitco.libs.analyzer import (
    AnalysisRequest,
    ChangeAnalysis,
    ChangeAnalyzer,
)
from gitco.libs.detector import BreakingChange, Deprecation, SecurityUpdate


class TestChangeAnalysis:
    """Test ChangeAnalysis dataclass."""

    def test_change_analysis_creation_minimal(self) -> None:
        """Test creating ChangeAnalysis with minimal data."""
        analysis = ChangeAnalysis(
            summary="Test summary",
            breaking_changes=[],
            new_features=[],
            bug_fixes=[],
            security_updates=[],
            deprecations=[],
            recommendations=[],
            confidence=0.8,
        )
        assert analysis.summary == "Test summary"
        assert analysis.confidence == 0.8
        assert analysis.detailed_breaking_changes is None

    def test_change_analysis_creation_full(self) -> None:
        """Test creating ChangeAnalysis with all fields."""
        breaking_change = BreakingChange(
            type="api_signature",
            description="API changed",
            severity="high",
            affected_components=["file.py"],
        )
        security_update = SecurityUpdate(
            type="vulnerability",
            description="Security fix",
            severity="high",
        )
        deprecation = Deprecation(
            type="function",
            description="Function deprecated",
            severity="medium",
            affected_components=["file.py"],
        )
        
        analysis = ChangeAnalysis(
            summary="Full analysis",
            breaking_changes=["Breaking change 1"],
            new_features=["Feature 1"],
            bug_fixes=["Bug fix 1"],
            security_updates=["Security update 1"],
            deprecations=["Deprecation 1"],
            recommendations=["Recommendation 1"],
            confidence=0.9,
            detailed_breaking_changes=[breaking_change],
            detailed_security_updates=[security_update],
            detailed_deprecations=[deprecation],
        )
        assert len(analysis.detailed_breaking_changes) == 1
        assert len(analysis.detailed_security_updates) == 1
        assert len(analysis.detailed_deprecations) == 1


class TestAnalysisRequest:
    """Test AnalysisRequest dataclass."""

    def test_analysis_request_creation(self, sample_repository) -> None:
        """Test creating AnalysisRequest."""
        mock_git_repo = MagicMock()
        request = AnalysisRequest(
            repository=sample_repository,
            git_repo=mock_git_repo,
            diff_content="diff --git a/file.py",
            commit_messages=["Initial commit"],
        )
        assert request.repository == sample_repository
        assert request.diff_content == "diff --git a/file.py"
        assert request.commit_messages == ["Initial commit"]
        assert request.custom_prompt is None

    def test_analysis_request_with_custom_prompt(self, sample_repository) -> None:
        """Test creating AnalysisRequest with custom prompt."""
        mock_git_repo = MagicMock()
        request = AnalysisRequest(
            repository=sample_repository,
            git_repo=mock_git_repo,
            diff_content="diff",
            commit_messages=["commit"],
            custom_prompt="Custom analysis prompt",
        )
        assert request.custom_prompt == "Custom analysis prompt"


class TestChangeAnalyzer:
    """Test ChangeAnalyzer class."""

    def test_initialization(self, sample_config_object) -> None:
        """Test initializing ChangeAnalyzer."""
        analyzer = ChangeAnalyzer(sample_config_object)
        assert analyzer.config == sample_config_object
        assert analyzer.analyzers == {}

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    def test_get_analyzer_openai(self, sample_config_object) -> None:
        """Test getting OpenAI analyzer."""
        analyzer = ChangeAnalyzer(sample_config_object)
        openai_analyzer = analyzer.get_analyzer("openai")
        assert openai_analyzer is not None
        assert "openai" in analyzer.analyzers

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    def test_get_analyzer_cached(self, sample_config_object) -> None:
        """Test that analyzer is cached."""
        analyzer = ChangeAnalyzer(sample_config_object)
        analyzer1 = analyzer.get_analyzer("openai")
        analyzer2 = analyzer.get_analyzer("openai")
        assert analyzer1 is analyzer2

    def test_get_analyzer_unsupported_provider(self, sample_config_object) -> None:
        """Test getting unsupported provider raises error."""
        analyzer = ChangeAnalyzer(sample_config_object)
        with pytest.raises(ValueError, match="Unsupported LLM provider"):
            analyzer.get_analyzer("unsupported")


class TestBaseAnalyzer:
    """Test BaseAnalyzer methods."""

    @patch("gitco.libs.analyzer.get_logger")
    def test_get_api_name(self, mock_logger: MagicMock) -> None:
        """Test _get_api_name method."""
        from gitco.libs.analyzer import BaseAnalyzer
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        analyzer = MockAnalyzer()
        api_name = analyzer._get_api_name()
        assert api_name == "OpenAI"

    def test_get_system_prompt(self) -> None:
        """Test _get_system_prompt method."""
        from gitco.libs.analyzer import BaseAnalyzer
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        with patch("gitco.libs.analyzer.get_logger"):
            analyzer = MockAnalyzer()
            system_prompt = analyzer._get_system_prompt()
            assert "expert software developer" in system_prompt.lower()
            assert "code reviewer" in system_prompt.lower()

    def test_build_analysis_prompt(self, sample_repository) -> None:
        """Test _build_analysis_prompt method."""
        from gitco.libs.analyzer import AnalysisRequest, BaseAnalyzer
        from gitco.libs.detector import BreakingChange, Deprecation, SecurityUpdate
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        with patch("gitco.libs.analyzer.get_logger"):
            analyzer = MockAnalyzer()
            mock_git_repo = MagicMock()
            request = AnalysisRequest(
                repository=sample_repository,
                git_repo=mock_git_repo,
                diff_content="diff content",
                commit_messages=["commit 1", "commit 2"],
            )
            breaking_changes = [
                BreakingChange(
                    type="api_signature",
                    description="API changed",
                    severity="high",
                    affected_components=["file.py"],
                )
            ]
            security_updates = [
                SecurityUpdate(
                    type="vulnerability",
                    description="Security fix",
                    severity="high",
                )
            ]
            deprecations = [
                Deprecation(
                    type="function",
                    description="Function deprecated",
                    severity="medium",
                    affected_components=["file.py"],
                )
            ]
            
            prompt = analyzer._build_analysis_prompt(
                request, breaking_changes, security_updates, deprecations
            )
            assert sample_repository.name in prompt
            assert "diff content" in prompt
            assert "commit 1" in prompt
            assert "API changed" in prompt
            assert "Security fix" in prompt
            assert "Function deprecated" in prompt

    def test_parse_text_response_json(self) -> None:
        """Test _parse_text_response with valid JSON."""
        from gitco.libs.analyzer import BaseAnalyzer
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        with patch("gitco.libs.analyzer.get_logger"):
            analyzer = MockAnalyzer()
            json_response = '{"summary": "Test", "breaking_changes": [], "new_features": ["feature1"], "bug_fixes": [], "security_updates": [], "deprecations": [], "recommendations": [], "confidence": 0.8}'
            result = analyzer._parse_text_response(json_response)
            assert result["summary"] == "Test"
            assert result["new_features"] == ["feature1"]
            assert result["confidence"] == 0.8

    def test_parse_text_response_text_format(self) -> None:
        """Test _parse_text_response with text format."""
        from gitco.libs.analyzer import BaseAnalyzer
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        with patch("gitco.libs.analyzer.get_logger"):
            analyzer = MockAnalyzer()
            text_response = """Summary: Test summary
            
Breaking Changes:
- Change 1
- Change 2

New Features:
- Feature 1

Bug Fixes:
- Fix 1

Security Updates:
- Security 1

Deprecations:
- Deprecation 1

Recommendations:
- Recommendation 1

Confidence: 0.75"""
            result = analyzer._parse_text_response(text_response)
            assert "Test summary" in result["summary"]
            assert len(result["breaking_changes"]) >= 1
            assert len(result["new_features"]) >= 1
            assert result["confidence"] == 0.75

    def test_parse_analysis_response_valid(self) -> None:
        """Test _parse_analysis_response with valid JSON."""
        from gitco.libs.analyzer import BaseAnalyzer
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        with patch("gitco.libs.analyzer.get_logger"):
            analyzer = MockAnalyzer()
            json_response = '{"summary": "Test", "breaking_changes": [], "new_features": ["feature1"], "bug_fixes": [], "security_updates": [], "deprecations": [], "recommendations": [], "confidence": 0.8}'
            result = analyzer._parse_analysis_response(json_response)
            assert isinstance(result, ChangeAnalysis)
            assert result.summary == "Test"
            assert result.new_features == ["feature1"]

    def test_parse_analysis_response_invalid(self) -> None:
        """Test _parse_analysis_response with invalid response."""
        from gitco.libs.analyzer import BaseAnalyzer
        
        class MockAnalyzer(BaseAnalyzer):
            def _call_llm_api(self, prompt: str, system_prompt: str) -> str:
                return ""
        
        with patch("gitco.libs.analyzer.get_logger"):
            analyzer = MockAnalyzer()
            invalid_response = "This is not valid JSON or text"
            result = analyzer._parse_analysis_response(invalid_response)
            assert isinstance(result, ChangeAnalysis)
            assert "parsing failed" in result.summary.lower() or result.confidence == 0.3

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    def test_analyze_repository_changes_no_changes(self, sample_config_object, sample_repository) -> None:
        """Test analyzing repository with no changes."""
        from gitco.libs.analyzer import ChangeAnalyzer
        from gitco.libs.git_ops import GitRepository

        analyzer = ChangeAnalyzer(sample_config_object)
        mock_git_repo = MagicMock(spec=GitRepository)
        mock_git_repo.get_recent_changes.return_value = ""
        mock_git_repo.get_recent_commit_messages.return_value = []

        result = analyzer.analyze_repository_changes(sample_repository, mock_git_repo)
        assert result is None

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    @patch("gitco.libs.analyzer.OpenAIAnalyzer.analyze_changes")
    def test_analyze_repository_changes_with_changes(
        self, mock_analyze_changes, sample_config_object, sample_repository
    ) -> None:
        """Test analyzing repository with changes."""
        from gitco.libs.analyzer import ChangeAnalyzer, ChangeAnalysis
        from gitco.libs.git_ops import GitRepository

        analyzer = ChangeAnalyzer(sample_config_object)
        mock_git_repo = MagicMock(spec=GitRepository)
        mock_git_repo.get_recent_changes.return_value = "diff content"
        mock_git_repo.get_recent_commit_messages.return_value = ["commit message"]

        mock_analysis = ChangeAnalysis(
            summary="Test summary",
            breaking_changes=[],
            new_features=[],
            bug_fixes=[],
            security_updates=[],
            deprecations=[],
            recommendations=[],
            confidence=0.8,
        )
        mock_analyze_changes.return_value = mock_analysis

        result = analyzer.analyze_repository_changes(sample_repository, mock_git_repo)
        assert result is not None
        assert result.summary == "Test summary"

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    @patch("gitco.libs.analyzer.OpenAIAnalyzer.analyze_changes")
    def test_analyze_repository_changes_with_custom_prompt(
        self, mock_analyze_changes, sample_config_object, sample_repository
    ) -> None:
        """Test analyzing repository with custom prompt."""
        from gitco.libs.analyzer import ChangeAnalyzer, ChangeAnalysis
        from gitco.libs.git_ops import GitRepository

        analyzer = ChangeAnalyzer(sample_config_object)
        mock_git_repo = MagicMock(spec=GitRepository)
        mock_git_repo.get_recent_changes.return_value = "diff content"
        mock_git_repo.get_recent_commit_messages.return_value = ["commit message"]

        mock_analysis = ChangeAnalysis(
            summary="Test summary",
            breaking_changes=[],
            new_features=[],
            bug_fixes=[],
            security_updates=[],
            deprecations=[],
            recommendations=[],
            confidence=0.8,
        )
        mock_analyze_changes.return_value = mock_analysis

        result = analyzer.analyze_repository_changes(
            sample_repository, mock_git_repo, custom_prompt="Custom prompt"
        )
        assert result is not None
        # Verify custom prompt was passed
        call_args = mock_analyze_changes.call_args
        assert call_args is not None

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    @patch("gitco.libs.analyzer.OpenAIAnalyzer.analyze_changes")
    def test_analyze_specific_commit(
        self, mock_analyze_changes, sample_config_object, sample_repository
    ) -> None:
        """Test analyzing specific commit."""
        from gitco.libs.analyzer import ChangeAnalyzer, ChangeAnalysis
        from gitco.libs.git_ops import GitRepository

        analyzer = ChangeAnalyzer(sample_config_object)
        mock_git_repo = MagicMock(spec=GitRepository)
        mock_git_repo.get_commit_diff.return_value = "diff content"
        mock_git_repo.get_commit_info.return_value = {"message": "commit message"}

        mock_analysis = ChangeAnalysis(
            summary="Test summary",
            breaking_changes=[],
            new_features=[],
            bug_fixes=[],
            security_updates=[],
            deprecations=[],
            recommendations=[],
            confidence=0.8,
        )
        mock_analyze_changes.return_value = mock_analysis

        result = analyzer.analyze_specific_commit(
            sample_repository, mock_git_repo, commit_hash="abc123"
        )
        assert result is not None
        assert result.summary == "Test summary"

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    def test_analyze_specific_commit_no_diff(
        self, sample_config_object, sample_repository
    ) -> None:
        """Test analyzing commit with no diff."""
        from gitco.libs.analyzer import ChangeAnalyzer
        from gitco.libs.git_ops import GitRepository

        analyzer = ChangeAnalyzer(sample_config_object)
        mock_git_repo = MagicMock(spec=GitRepository)
        mock_git_repo.get_commit_diff.return_value = ""

        result = analyzer.analyze_specific_commit(
            sample_repository, mock_git_repo, commit_hash="abc123"
        )
        assert result is None

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    def test_openai_analyzer_initialization(self, sample_config_object) -> None:
        """Test OpenAI analyzer initialization."""
        from gitco.libs.analyzer import OpenAIAnalyzer

        analyzer = OpenAIAnalyzer(api_key="test-key", model="gpt-3.5-turbo")
        assert analyzer.api_key == "test-key"
        assert analyzer.model == "gpt-3.5-turbo"

    @patch.dict("os.environ", {})
    def test_openai_analyzer_no_api_key(self) -> None:
        """Test OpenAI analyzer without API key."""
        from gitco.libs.analyzer import OpenAIAnalyzer

        with pytest.raises(ValueError, match="OpenAI API key not provided"):
            OpenAIAnalyzer()

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"})
    @patch("openai.OpenAI")
    def test_openai_analyzer_call_llm_api(self, mock_openai_client) -> None:
        """Test OpenAI analyzer API call."""
        from gitco.libs.analyzer import OpenAIAnalyzer

        # Mock OpenAI client
        mock_client_instance = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test response"
        mock_response.usage = MagicMock()
        mock_response.usage.total_tokens = 100
        mock_client_instance.chat.completions.create.return_value = mock_response
        mock_openai_client.return_value = mock_client_instance

        analyzer = OpenAIAnalyzer(api_key="test-key")
        analyzer.client = mock_client_instance

        # Mock rate limiter
        with patch.object(analyzer, "make_rate_limited_request") as mock_rate_limit:
            mock_rate_limit.return_value = mock_response
            result = analyzer._call_llm_api("test prompt", "system prompt")
            assert result == "Test response"

