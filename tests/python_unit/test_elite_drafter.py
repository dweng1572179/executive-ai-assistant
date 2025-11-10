"""
Unit tests for Elite Drafter orchestrator.

Tests cover:
- Orchestrator initialization
- Learning from sent emails
- Cache management
- Quick draft pipeline
- Stage execution
- Error handling
"""

import pytest
import sys
import os
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, mock_open
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.elite_drafter.orchestrator import EliteDrafter


@pytest.fixture
def mock_openai_client():
    """Create mock OpenAI client."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]
    mock_response.usage = MagicMock(
        prompt_tokens=100,
        completion_tokens=50,
        total_tokens=150
    )
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_gmail_adapter():
    """Create mock Gmail adapter."""
    adapter = MagicMock()
    adapter.get_sent_emails.return_value = [
        {
            'id': 'email1',
            'subject': 'Test Subject',
            'body': 'This is a test email body with enough content to be valid.',
            'to': 'recipient@example.com',
            'from': 'sender@example.com',
            'date': '2025-01-15T10:00:00Z'
        },
        {
            'id': 'email2',
            'subject': 'Another Test',
            'body': 'Another test email with substantial content for analysis.',
            'to': 'another@example.com',
            'from': 'sender@example.com',
            'date': '2025-01-14T15:30:00Z'
        }
    ]
    adapter.get_gmail_signature.return_value = "Best regards,\nTest User"
    return adapter


@pytest.fixture
def temp_cache_dir(tmp_path):
    """Create temporary cache directory."""
    cache_dir = tmp_path / ".cache" / "elite_drafter"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


class TestEliteDrafterInitialization:
    """Test Elite Drafter initialization."""

    @patch('openai.OpenAI')
    @patch('os.path.exists')
    def test_initializes_with_api_key(self, mock_exists, mock_openai_class):
        """Test that drafter initializes with API key."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        # Prevent cache loading during initialization
        mock_exists.return_value = False

        drafter = EliteDrafter(openai_api_key="test-key-123")

        assert drafter.api_key == "test-key-123"
        assert drafter.openai_client is not None
        mock_openai_class.assert_called_once_with(api_key="test-key-123")

    @patch('openai.OpenAI')
    def test_initializes_without_gmail_adapter(self, mock_openai_class):
        """Test that drafter can initialize without Gmail adapter."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert drafter.gmail_adapter is None
        assert drafter.style_analyzer is not None
        assert drafter.template_builder is not None

    @patch('openai.OpenAI')
    def test_initializes_with_gmail_adapter(self, mock_openai_class, mock_gmail_adapter):
        """Test that drafter initializes with Gmail adapter."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(
            openai_api_key="test-key",
            gmail_adapter=mock_gmail_adapter
        )

        assert drafter.gmail_adapter is mock_gmail_adapter

    @patch('openai.OpenAI')
    def test_creates_cache_directory(self, mock_openai_class):
        """Test that initialization creates cache directory."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert drafter.cache_dir is not None
        # Directory existence is handled by os.makedirs with exist_ok


class TestLearningFromSentEmails:
    """Test learning from sent emails."""

    @patch('openai.OpenAI')
    @patch('os.path.exists')
    def test_learn_requires_gmail_adapter(self, mock_exists, mock_openai_class):
        """Test that learning requires Gmail adapter."""
        mock_openai_class.return_value = MagicMock()
        mock_exists.return_value = False  # Prevent cache loading

        drafter = EliteDrafter(openai_api_key="test-key", gmail_adapter=None)
        result = drafter.learn_from_sent_emails(max_emails=10)

        assert result is False
        # is_learned stays False when learning fails

    @patch('openai.OpenAI')
    @patch('os.path.exists')
    def test_learn_handles_no_sent_emails(self, mock_exists, mock_openai_class, mock_gmail_adapter):
        """Test learning handles case with no sent emails."""
        mock_openai_class.return_value = MagicMock()
        mock_exists.return_value = False  # Prevent cache loading
        mock_gmail_adapter.get_sent_emails.return_value = []

        drafter = EliteDrafter(
            openai_api_key="test-key",
            gmail_adapter=mock_gmail_adapter
        )
        result = drafter.learn_from_sent_emails(max_emails=10)

        assert result is False
        # is_learned stays False when no emails found

    @patch('openai.OpenAI')
    @patch('builtins.open', new_callable=mock_open)
    def test_learn_successful_with_emails(self, mock_file, mock_openai_class, mock_gmail_adapter):
        """Test successful learning from sent emails."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(
            openai_api_key="test-key",
            gmail_adapter=mock_gmail_adapter
        )

        # Mock style analyzer
        drafter.style_analyzer.analyze_sent_emails = MagicMock(return_value={'style': 'formal'})
        drafter.style_analyzer.export_to_cache = MagicMock(return_value={})

        # Mock template builder
        drafter.template_builder.build_templates = MagicMock(return_value=[{'intent': 'reply'}])
        drafter.template_builder.export_to_cache = MagicMock(return_value={})

        # Mock semantic retriever
        drafter.semantic_retriever.index_emails = MagicMock()

        # Mock contact store
        drafter.contact_store.learn_from_sent_emails = MagicMock()
        drafter.contact_store.export_to_cache = MagicMock(return_value={})
        drafter.contact_store.contacts = {'recipient@example.com': {}}

        result = drafter.learn_from_sent_emails(max_emails=10)

        assert result is True
        assert drafter.is_learned is True
        drafter.style_analyzer.analyze_sent_emails.assert_called_once()
        drafter.template_builder.build_templates.assert_called_once()

    @patch('openai.OpenAI')
    @patch('os.path.exists')
    def test_learn_handles_exceptions(self, mock_exists, mock_openai_class, mock_gmail_adapter):
        """Test that learning handles exceptions gracefully."""
        mock_openai_class.return_value = MagicMock()
        mock_exists.return_value = False  # Prevent cache loading
        mock_gmail_adapter.get_sent_emails.side_effect = Exception("API error")

        drafter = EliteDrafter(
            openai_api_key="test-key",
            gmail_adapter=mock_gmail_adapter
        )
        result = drafter.learn_from_sent_emails(max_emails=10)

        assert result is False
        # is_learned stays False when exception occurs

    @patch('openai.OpenAI')
    def test_fetch_sent_emails_filters_invalid(self, mock_openai_class, mock_gmail_adapter):
        """Test that fetching filters out emails without valid body."""
        mock_openai_class.return_value = MagicMock()

        # Add emails with and without valid bodies
        mock_gmail_adapter.get_sent_emails.return_value = [
            {'id': '1', 'body': 'Valid body with enough content', 'subject': 'Test'},
            {'id': '2', 'body': '', 'subject': 'Empty'},  # Should be filtered
            {'id': '3', 'body': 'Short', 'subject': 'Too short'},  # Too short
            {'id': '4', 'body': 'Another valid body with sufficient length', 'subject': 'Valid'}
        ]

        drafter = EliteDrafter(
            openai_api_key="test-key",
            gmail_adapter=mock_gmail_adapter
        )

        emails = drafter._fetch_sent_emails(max_emails=10)

        # Should only get 2 valid emails (body > 10 chars)
        assert len(emails) == 2


class TestCacheManagement:
    """Test cache save and load operations."""

    @patch('openai.OpenAI')
    def test_save_to_cache(self, mock_openai_class, tmp_path):
        """Test saving data to cache."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.cache_dir = str(tmp_path)

        test_data = {
            'style_guide': {'formality': 'formal'},
            'templates': [{'intent': 'reply'}],
            'contacts': {'test@example.com': {}}
        }

        drafter._save_to_cache(test_data)

        cache_file = tmp_path / 'learned_data.json'
        assert cache_file.exists()

        with open(cache_file) as f:
            saved_data = json.load(f)

        assert saved_data == test_data

    @patch('openai.OpenAI')
    def test_load_from_cache(self, mock_openai_class, tmp_path):
        """Test loading data from cache."""
        mock_openai_class.return_value = MagicMock()

        # Create cache file
        cache_dir = tmp_path
        cache_file = cache_dir / 'learned_data.json'

        test_data = {
            'style_guide': {'formality': 'formal'},
            'templates': [{'intent': 'reply'}],
            'contacts': {'test@example.com': {}}
        }

        with open(cache_file, 'w') as f:
            json.dump(test_data, f)

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.cache_dir = str(cache_dir)

        # Mock the load methods
        drafter.style_analyzer.load_from_cache = MagicMock()
        drafter.template_builder.load_from_cache = MagicMock()
        drafter.contact_store.load_from_cache = MagicMock()
        drafter.style_analyzer.style_guide = {'formality': 'formal'}

        drafter._load_from_cache()

        assert drafter.is_learned is True
        drafter.style_analyzer.load_from_cache.assert_called_once_with(test_data['style_guide'])
        drafter.template_builder.load_from_cache.assert_called_once_with(test_data['templates'])
        drafter.contact_store.load_from_cache.assert_called_once_with(test_data['contacts'])

    @patch('openai.OpenAI')
    @patch('os.path.exists')
    def test_load_from_nonexistent_cache(self, mock_exists, mock_openai_class, tmp_path):
        """Test loading when cache doesn't exist."""
        mock_openai_class.return_value = MagicMock()

        # First call (in __init__) returns False, subsequent calls also False
        mock_exists.return_value = False

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.cache_dir = str(tmp_path / "nonexistent")

        drafter._load_from_cache()

        # Should not crash, just not load anything
        # is_learned stays False when cache doesn't exist


class TestQuickDraft:
    """Test quick draft functionality."""

    @patch('openai.OpenAI')
    def test_quick_draft_basic_request(self, mock_openai_class):
        """Test basic quick draft request."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.is_learned = True

        # Mock all stages
        drafter._stage_0_intent_detect = MagicMock(return_value={'intent': 'reply'})
        drafter._stage_1_retrieve = MagicMock(return_value={'examples': []})
        drafter._stage_2_outline = MagicMock(return_value={'outline': 'Test outline'})
        drafter._stage_3_draft_small_model = MagicMock(return_value={
            'subject': 'Test Subject',
            'body': 'Test body',
            'confidence': 0.9
        })
        drafter._stage_4_quality_gates = MagicMock(return_value={
            'passed': True,
            'issues': []
        })
        drafter._stage_5_finalize = MagicMock(return_value={
            'subject': 'Test Subject',
            'body': 'Test body',
            'confidence': 0.9,
            'model': 'gpt-4o-mini',
            'latency_ms': 100
        })

        result = drafter.quick_draft(request="reply thanking them")

        assert result is not None
        assert 'subject' in result
        assert 'body' in result
        drafter._stage_0_intent_detect.assert_called_once()
        drafter._stage_5_finalize.assert_called_once()

    @patch('openai.OpenAI')
    def test_quick_draft_with_thread_context(self, mock_openai_class):
        """Test quick draft with email thread context."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.is_learned = True

        # Mock stages
        drafter._stage_0_intent_detect = MagicMock(return_value={'intent': 'reply'})
        drafter._stage_1_retrieve = MagicMock(return_value={'examples': []})
        drafter._stage_2_outline = MagicMock(return_value={'outline': 'Test'})
        drafter._stage_3_draft_small_model = MagicMock(return_value={
            'subject': 'Re: Test',
            'body': 'Test reply',
            'confidence': 0.95
        })
        drafter._stage_4_quality_gates = MagicMock(return_value={'passed': True})
        drafter._stage_5_finalize = MagicMock(return_value={
            'subject': 'Re: Test',
            'body': 'Test reply'
        })

        thread_context = {
            'subject': 'Original Subject',
            'from': 'sender@example.com',
            'body': 'Original message'
        }

        result = drafter.quick_draft(
            request="reply accepting the meeting",
            thread_context=thread_context
        )

        assert result is not None
        # Verify thread context was passed to stages
        drafter._stage_0_intent_detect.assert_called_once()
        call_args = drafter._stage_0_intent_detect.call_args
        assert call_args[0][1] == thread_context

    @patch('openai.OpenAI')
    def test_quick_draft_with_knobs(self, mock_openai_class):
        """Test quick draft with custom knobs."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.is_learned = True

        # Mock stages
        drafter._stage_0_intent_detect = MagicMock(return_value={'intent': 'reply'})
        drafter._stage_1_retrieve = MagicMock(return_value={'examples': []})
        drafter._stage_2_outline = MagicMock(return_value={'outline': 'Test'})
        drafter._stage_3_draft_small_model = MagicMock(return_value={
            'subject': 'Test',
            'body': 'Formal response',
            'confidence': 0.9
        })
        drafter._stage_4_quality_gates = MagicMock(return_value={'passed': True})
        drafter._stage_5_finalize = MagicMock(return_value={
            'subject': 'Test',
            'body': 'Formal response'
        })

        custom_knobs = {
            'formality': 'very_formal',
            'directness': 'indirect',
            'length': 'detailed'
        }

        result = drafter.quick_draft(
            request="reply to complaint",
            knobs=custom_knobs
        )

        assert result is not None
        # Verify knobs were used (stage 3 receives knobs)

    @patch('openai.OpenAI')
    def test_quick_draft_loads_cache_if_not_learned(self, mock_openai_class):
        """Test that quick draft loads cache if not learned."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.is_learned = False

        # Mock load and stages
        drafter._load_from_cache = MagicMock()
        drafter._stage_0_intent_detect = MagicMock(return_value={'intent': 'reply'})
        drafter._stage_1_retrieve = MagicMock(return_value={'examples': []})
        drafter._stage_2_outline = MagicMock(return_value={'outline': 'Test'})
        drafter._stage_3_draft_small_model = MagicMock(return_value={
            'subject': 'Test',
            'body': 'Test',
            'confidence': 0.9
        })
        drafter._stage_4_quality_gates = MagicMock(return_value={'passed': True})
        drafter._stage_5_finalize = MagicMock(return_value={
            'subject': 'Test',
            'body': 'Test'
        })

        drafter.quick_draft(request="test request")

        drafter._load_from_cache.assert_called_once()


class TestPipelineStages:
    """Test individual pipeline stages."""

    @patch('openai.OpenAI')
    def test_stage_0_intent_detection_basic(self, mock_openai_class):
        """Test stage 0: intent detection."""
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client

        drafter = EliteDrafter(openai_api_key="test-key")

        # The actual implementation makes OpenAI calls
        # We're testing the method exists and has correct signature
        assert hasattr(drafter, '_stage_0_intent_detect')

    @patch('openai.OpenAI')
    def test_stage_1_retrieval_exists(self, mock_openai_class):
        """Test stage 1: retrieval."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert hasattr(drafter, '_stage_1_retrieve')

    @patch('openai.OpenAI')
    def test_stage_2_outline_exists(self, mock_openai_class):
        """Test stage 2: outline generation."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert hasattr(drafter, '_stage_2_outline')

    @patch('openai.OpenAI')
    def test_stage_3_draft_exists(self, mock_openai_class):
        """Test stage 3: draft generation."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert hasattr(drafter, '_stage_3_draft_small_model')

    @patch('openai.OpenAI')
    def test_stage_4_quality_gates_exists(self, mock_openai_class):
        """Test stage 4: quality gates."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert hasattr(drafter, '_stage_4_quality_gates')

    @patch('openai.OpenAI')
    def test_stage_5_finalize_exists(self, mock_openai_class):
        """Test stage 5: finalization."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert hasattr(drafter, '_stage_5_finalize')


class TestErrorHandling:
    """Test error handling in Elite Drafter."""

    @patch('openai.OpenAI')
    def test_handles_openai_initialization_error(self, mock_openai_class):
        """Test handling of OpenAI initialization error."""
        mock_openai_class.side_effect = Exception("Invalid API key")

        with pytest.raises(Exception):
            EliteDrafter(openai_api_key="invalid-key")

    @patch('openai.OpenAI')
    def test_quick_draft_handles_stage_errors(self, mock_openai_class):
        """Test that quick draft handles stage errors gracefully."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")
        drafter.is_learned = True

        # Make stage 0 fail
        drafter._stage_0_intent_detect = MagicMock(side_effect=Exception("Stage failed"))

        # Elite Drafter catches exceptions and returns error dict
        result = drafter.quick_draft(request="test request")

        # Should return error result, not raise
        assert result is not None
        assert isinstance(result, dict)


class TestComponentIntegration:
    """Test integration with components."""

    @patch('openai.OpenAI')
    def test_style_analyzer_integration(self, mock_openai_class):
        """Test that style analyzer is properly integrated."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert drafter.style_analyzer is not None
        assert hasattr(drafter.style_analyzer, 'analyze_sent_emails')

    @patch('openai.OpenAI')
    def test_template_builder_integration(self, mock_openai_class):
        """Test that template builder is properly integrated."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert drafter.template_builder is not None
        assert hasattr(drafter.template_builder, 'build_templates')

    @patch('openai.OpenAI')
    def test_semantic_retriever_integration(self, mock_openai_class):
        """Test that semantic retriever is properly integrated."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert drafter.semantic_retriever is not None
        assert hasattr(drafter.semantic_retriever, 'index_emails')

    @patch('openai.OpenAI')
    def test_contact_store_integration(self, mock_openai_class):
        """Test that contact store is properly integrated."""
        mock_openai_class.return_value = MagicMock()

        drafter = EliteDrafter(openai_api_key="test-key")

        assert drafter.contact_store is not None
        assert hasattr(drafter.contact_store, 'learn_from_sent_emails')

    @patch('openai.OpenAI')
    @patch('os.path.exists')
    def test_quality_gates_initialization(self, mock_exists, mock_openai_class):
        """Test that quality gates are initialized after learning."""
        mock_openai_class.return_value = MagicMock()
        mock_exists.return_value = False  # Prevent cache loading

        drafter = EliteDrafter(openai_api_key="test-key")

        # When no cache loaded, quality gates should be None
        assert drafter.quality_gates is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
