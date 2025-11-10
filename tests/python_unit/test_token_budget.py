"""
Unit tests for token budget optimization (src/utils/token_budget.py).

Tests cover:
- Token counting accuracy
- Budget enforcement
- Smart truncation
- Email list truncation
- Cost estimation
- Usage tracking
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.token_budget import (
    TokenBudgetManager,
    OperationType,
    TOKEN_BUDGETS
)


class TestTokenCounting:
    """Test token counting functionality."""

    def test_count_tokens_simple_text(self):
        """Test token counting for simple text."""
        manager = TokenBudgetManager()

        text = "Hello, world!"
        tokens = manager.count_tokens(text)

        assert isinstance(tokens, int)
        assert tokens > 0
        # "Hello, world!" should be around 3-4 tokens
        assert 2 <= tokens <= 5

    def test_count_tokens_empty_string(self):
        """Test token counting for empty string."""
        manager = TokenBudgetManager()

        tokens = manager.count_tokens("")

        assert tokens == 0

    def test_count_tokens_long_text(self):
        """Test token counting for long text."""
        manager = TokenBudgetManager()

        text = " ".join(["word"] * 100)  # 100 words
        tokens = manager.count_tokens(text)

        # Should be roughly 100 tokens (one per word)
        assert 90 <= tokens <= 150

    def test_count_tokens_consistent(self):
        """Test that token counting is consistent."""
        manager = TokenBudgetManager()

        text = "This is a test message"
        tokens1 = manager.count_tokens(text)
        tokens2 = manager.count_tokens(text)

        assert tokens1 == tokens2


class TestBudgetEnforcement:
    """Test budget enforcement."""

    def test_is_within_budget_small_text(self):
        """Test that small text is within budget."""
        manager = TokenBudgetManager()

        text = "Hello, this is a short message."
        is_within = manager.is_within_budget(text, OperationType.CHAT_MESSAGE)

        assert is_within is True

    def test_is_within_budget_large_text(self):
        """Test that very large text exceeds budget."""
        manager = TokenBudgetManager()

        # Create text that definitely exceeds budget
        text = " ".join(["word"] * 10000)  # ~10000 tokens
        is_within = manager.is_within_budget(text, OperationType.CHAT_MESSAGE)

        assert is_within is False

    def test_budget_different_for_operations(self):
        """Test that different operations have different budgets."""
        # Verify budget constants exist
        assert OperationType.CHAT_SYSTEM in TOKEN_BUDGETS
        assert OperationType.CHAT_MESSAGE in TOKEN_BUDGETS
        assert OperationType.DRAFT_SYSTEM in TOKEN_BUDGETS

        # Verify budgets are reasonable
        assert TOKEN_BUDGETS[OperationType.CHAT_SYSTEM] > 0
        assert TOKEN_BUDGETS[OperationType.CHAT_MESSAGE] > 0


class TestSmartTruncation:
    """Test smart truncation with prefix/suffix preservation."""

    def test_truncate_small_text_unchanged(self):
        """Test that small text is not truncated."""
        manager = TokenBudgetManager()

        text = "This is a small text."
        truncated, original_tokens, final_tokens = manager.truncate_to_budget(
            text,
            OperationType.CHAT_MESSAGE
        )

        assert truncated == text
        assert original_tokens == final_tokens

    def test_truncate_large_text_reduces_size(self):
        """Test that large text is truncated."""
        manager = TokenBudgetManager()

        # Create text that exceeds budget
        text = " ".join(["word"] * 5000)  # ~5000 tokens
        truncated, original_tokens, final_tokens = manager.truncate_to_budget(
            text,
            OperationType.CHAT_MESSAGE,
            preserve_prefix=100,
            preserve_suffix=100
        )

        assert len(truncated) < len(text)
        assert original_tokens > final_tokens
        assert final_tokens <= TOKEN_BUDGETS[OperationType.CHAT_MESSAGE]

    def test_truncate_preserves_prefix(self):
        """Test that prefix is preserved during truncation."""
        manager = TokenBudgetManager()

        text = "PREFIX " + " ".join(["middle"] * 5000) + " SUFFIX"
        truncated, _, _ = manager.truncate_to_budget(
            text,
            OperationType.CHAT_MESSAGE,
            preserve_prefix=20,
            preserve_suffix=20
        )

        assert "PREFIX" in truncated[:50]  # Prefix should be near start

    def test_truncate_preserves_suffix(self):
        """Test that suffix is preserved during truncation."""
        manager = TokenBudgetManager()

        text = "PREFIX " + " ".join(["middle"] * 5000) + " SUFFIX"
        truncated, _, _ = manager.truncate_to_budget(
            text,
            OperationType.CHAT_MESSAGE,
            preserve_prefix=20,
            preserve_suffix=20
        )

        assert "SUFFIX" in truncated[-50:]  # Suffix should be near end

    def test_truncate_includes_notice(self):
        """Test that truncation notice is included."""
        manager = TokenBudgetManager()

        text = " ".join(["word"] * 5000)
        truncated, original_tokens, final_tokens = manager.truncate_to_budget(
            text,
            OperationType.CHAT_MESSAGE
        )

        if original_tokens > final_tokens:
            assert "truncated" in truncated.lower()


class TestEmailListTruncation:
    """Test email list truncation for budget."""

    def test_truncate_email_list_small_list(self):
        """Test that small email list is not truncated."""
        manager = TokenBudgetManager()

        emails = [
            {'subject': 'Test 1', 'snippet': 'Content 1'},
            {'subject': 'Test 2', 'snippet': 'Content 2'}
        ]

        truncated, original, final = manager.truncate_email_list(
            emails,
            OperationType.DRAFT_CONTEXT
        )

        assert len(truncated) == len(emails)
        assert original == final

    def test_truncate_email_list_large_list(self):
        """Test that large email list is truncated."""
        manager = TokenBudgetManager()

        # Create many emails
        emails = [
            {'subject': f'Test {i}', 'snippet': 'Content ' * 50}
            for i in range(100)
        ]

        truncated, original, final = manager.truncate_email_list(
            emails,
            OperationType.DRAFT_CONTEXT,
            max_emails=None  # Let budget decide
        )

        assert len(truncated) < len(emails)
        assert final < original

    def test_truncate_email_list_prioritizes_important(self):
        """Test that important emails are prioritized."""
        manager = TokenBudgetManager()

        emails = [
            {'subject': 'Normal 1', 'snippet': 'Content', 'is_important': False},
            {'subject': 'Important 1', 'snippet': 'Content', 'is_important': True},
            {'subject': 'Normal 2', 'snippet': 'Content', 'is_important': False},
            {'subject': 'Important 2', 'snippet': 'Content', 'is_important': True},
        ]

        truncated, _, _ = manager.truncate_email_list(
            emails,
            OperationType.DRAFT_CONTEXT,
            max_emails=2
        )

        # Important emails should be first
        assert len(truncated) == 2
        important_subjects = [e['subject'] for e in truncated if e.get('is_important')]
        assert len(important_subjects) == 2

    def test_truncate_email_list_respects_max_emails(self):
        """Test that max_emails parameter is respected."""
        manager = TokenBudgetManager()

        emails = [{'subject': f'Test {i}'} for i in range(50)]

        truncated, _, _ = manager.truncate_email_list(
            emails,
            OperationType.DRAFT_CONTEXT,
            max_emails=10
        )

        assert len(truncated) <= 10


class TestCostEstimation:
    """Test cost estimation functionality."""

    def test_estimate_cost_gpt4o_mini(self):
        """Test cost estimation for gpt-4o-mini."""
        manager = TokenBudgetManager()

        cost = manager.estimate_cost(
            input_tokens=1000,
            output_tokens=500,
            model='gpt-4o-mini'
        )

        assert isinstance(cost, float)
        assert cost > 0
        # gpt-4o-mini: $0.15/$0.60 per 1M tokens
        # 1000 input + 500 output should be < $0.01
        assert cost < 0.01

    def test_estimate_cost_gpt4o(self):
        """Test cost estimation for gpt-4o."""
        manager = TokenBudgetManager()

        cost = manager.estimate_cost(
            input_tokens=1000,
            output_tokens=500,
            model='gpt-4o'
        )

        assert isinstance(cost, float)
        assert cost > 0
        # gpt-4o is more expensive than gpt-4o-mini
        cost_mini = manager.estimate_cost(1000, 500, 'gpt-4o-mini')
        assert cost > cost_mini

    def test_estimate_cost_zero_tokens(self):
        """Test cost estimation with zero tokens."""
        manager = TokenBudgetManager()

        cost = manager.estimate_cost(
            input_tokens=0,
            output_tokens=0,
            model='gpt-4o-mini'
        )

        assert cost == 0.0


class TestUsageTracking:
    """Test usage tracking and statistics."""

    def test_log_usage_tracks_tokens(self):
        """Test that usage logging tracks tokens."""
        manager = TokenBudgetManager()

        initial_input = manager.total_input_tokens
        initial_output = manager.total_output_tokens

        manager.log_usage(
            OperationType.CHAT_SYSTEM,
            input_tokens=100,
            output_tokens=50,
            model='gpt-4o-mini'
        )

        assert manager.total_input_tokens == initial_input + 100
        assert manager.total_output_tokens == initial_output + 50

    def test_log_usage_tracks_operations(self):
        """Test that usage logging tracks operation counts."""
        manager = TokenBudgetManager()

        initial_count = manager.operation_counts.get(OperationType.CHAT_SYSTEM, 0)

        manager.log_usage(
            OperationType.CHAT_SYSTEM,
            input_tokens=100,
            output_tokens=50
        )

        assert manager.operation_counts[OperationType.CHAT_SYSTEM] == initial_count + 1

    def test_get_stats_returns_summary(self):
        """Test that get_stats returns usage summary."""
        manager = TokenBudgetManager()

        manager.log_usage(OperationType.CHAT_SYSTEM, 100, 50)
        manager.log_usage(OperationType.CHAT_MESSAGE, 200, 100)

        stats = manager.get_stats()

        assert 'total_input_tokens' in stats
        assert 'total_output_tokens' in stats
        assert 'total_tokens' in stats
        assert 'total_cost_usd' in stats
        assert 'operation_counts' in stats

        assert stats['total_input_tokens'] >= 300
        assert stats['total_output_tokens'] >= 150


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_count_tokens_unicode(self):
        """Test token counting with unicode characters."""
        manager = TokenBudgetManager()

        text = "Hello 你好 مرحبا"
        tokens = manager.count_tokens(text)

        assert tokens > 0

    def test_truncate_very_small_budget(self):
        """Test truncation with very small budget."""
        manager = TokenBudgetManager()

        text = "This is a test"
        # Use custom operation with small budget
        truncated, orig, final = manager.truncate_to_budget(
            text,
            OperationType.CHAT_MESSAGE,
            preserve_prefix=5,
            preserve_suffix=0
        )

        assert len(truncated) <= len(text)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
