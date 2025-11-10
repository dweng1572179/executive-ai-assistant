"""
Token Budget Optimization - Smart token management for AI API calls (#AI-21).

Controls token usage across different operations to minimize costs while
maintaining quality. Implements intelligent truncation and prioritization.

Strategy:
- Set operation-specific token budgets (chat, drafting, etc.)
- Count tokens accurately using tiktoken
- Smart truncation preserving high-priority content
- Real-time monitoring and warnings
"""

from enum import Enum
from typing import Dict, List, Optional, Tuple

import tiktoken


class OperationType(Enum):
    """AI operation types with different token budgets."""

    CHAT_SYSTEM = "chat_system"  # System prompt for chat
    CHAT_MESSAGE = "chat_message"  # User message
    DRAFT_SYSTEM = "draft_system"  # Elite Drafter system prompt
    DRAFT_CONTEXT = "draft_context"  # Draft context (emails, etc.)


# Token budgets for different operations (#AI-21)
TOKEN_BUDGETS = {
    OperationType.CHAT_SYSTEM: 4000,  # System prompt budget for chat
    OperationType.CHAT_MESSAGE: 2000,  # User message budget
    OperationType.DRAFT_SYSTEM: 2000,  # Draft system prompt budget
    OperationType.DRAFT_CONTEXT: 3000,  # Draft context budget
}

# Token cost per 1K tokens (approximate, as of Oct 2024)
TOKEN_COSTS_USD = {
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},  # $0.15/$0.60 per 1M
    "gpt-4o": {"input": 0.0025, "output": 0.01},  # $2.50/$10.00 per 1M
    "gpt-4": {"input": 0.03, "output": 0.06},  # $30/$60 per 1M
}


class TokenBudgetManager:
    """
    Manages token budgets for AI operations (#AI-21).

    Provides token counting, budget enforcement, and smart truncation.
    """

    def __init__(self, encoding_name: str = "cl100k_base"):
        """
        Initialize token budget manager.

        Args:
            encoding_name: Tiktoken encoding name (cl100k_base for GPT-4/ChatGPT)
        """
        try:
            self.encoding = tiktoken.get_encoding(encoding_name)
        except Exception as e:
            print(f"⚠️ Failed to load tiktoken encoding: {e}")
            self.encoding = None

        # Token usage stats
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.operation_counts = {op: 0 for op in OperationType}

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count

        Returns:
            Token count
        """
        if not self.encoding:
            # Fallback: rough estimate (1 token ≈ 4 characters)
            return len(text) // 4

        try:
            return len(self.encoding.encode(text))
        except Exception as e:
            print(f"⚠️ Token counting failed: {e}")
            return len(text) // 4

    def is_within_budget(self, text: str, operation: OperationType) -> bool:
        """
        Check if text is within token budget for operation.

        Args:
            text: Text to check
            operation: Operation type

        Returns:
            True if within budget, False otherwise
        """
        token_count = self.count_tokens(text)
        budget = TOKEN_BUDGETS.get(operation, 2000)
        return token_count <= budget

    def truncate_to_budget(
        self, text: str, operation: OperationType, preserve_prefix: int = 500, preserve_suffix: int = 500
    ) -> Tuple[str, int, int]:
        """
        Truncate text to fit within budget, preserving important parts.

        Strategy: Preserve prefix (recent/important) and suffix (instructions),
        truncate middle if needed.

        Args:
            text: Text to truncate
            operation: Operation type
            preserve_prefix: Characters to preserve at start
            preserve_suffix: Characters to preserve at end

        Returns:
            Tuple of (truncated_text, original_tokens, final_tokens)
        """
        original_tokens = self.count_tokens(text)
        budget = TOKEN_BUDGETS.get(operation, 2000)

        if original_tokens <= budget:
            return text, original_tokens, original_tokens

        # Need to truncate - preserve prefix and suffix
        prefix = text[:preserve_prefix]
        suffix = text[-preserve_suffix:] if preserve_suffix > 0 else ""

        # Calculate how much we can keep in middle
        prefix_tokens = self.count_tokens(prefix)
        suffix_tokens = self.count_tokens(suffix) if suffix else 0
        truncation_notice = "\n\n[... context truncated to fit token budget ...]\n\n"
        notice_tokens = self.count_tokens(truncation_notice)

        available_tokens = budget - prefix_tokens - suffix_tokens - notice_tokens

        if available_tokens < 0:
            # Prefix + suffix already exceed budget - just keep prefix
            max_prefix_tokens = budget - notice_tokens
            truncated_text = self._truncate_to_tokens(text, max_prefix_tokens)
            truncated_text += "\n\n[... context truncated ...]"
            final_tokens = self.count_tokens(truncated_text)
            return truncated_text, original_tokens, final_tokens

        # Build truncated text: prefix + notice + suffix
        truncated_text = prefix + truncation_notice + suffix
        final_tokens = self.count_tokens(truncated_text)

        print(f"⚠️ Token budget: Truncated {original_tokens} → {final_tokens} tokens ({operation.value})")

        return truncated_text, original_tokens, final_tokens

    def _truncate_to_tokens(self, text: str, max_tokens: int) -> str:
        """
        Truncate text to maximum token count.

        Args:
            text: Text to truncate
            max_tokens: Maximum tokens

        Returns:
            Truncated text
        """
        if not self.encoding:
            # Fallback: character-based truncation (rough)
            max_chars = max_tokens * 4
            return text[:max_chars]

        try:
            tokens = self.encoding.encode(text)
            if len(tokens) <= max_tokens:
                return text

            truncated_tokens = tokens[:max_tokens]
            return self.encoding.decode(truncated_tokens)
        except Exception as e:
            print(f"⚠️ Token truncation failed: {e}")
            max_chars = max_tokens * 4
            return text[:max_chars]

    def truncate_email_list(
        self, emails: List[Dict], operation: OperationType, max_emails: Optional[int] = None
    ) -> Tuple[List[Dict], int, int]:
        """
        Truncate email list to fit budget, keeping most recent/important.

        Args:
            emails: List of email dicts
            operation: Operation type
            max_emails: Maximum emails to keep (if specified)

        Returns:
            Tuple of (truncated_emails, original_count, final_count)
        """
        original_count = len(emails)
        budget = TOKEN_BUDGETS.get(operation, 3000)

        # Sort emails by priority: important > starred > recent
        def email_priority(email: Dict) -> Tuple[int, int, str]:
            is_important = email.get("is_important", False)
            is_starred = email.get("is_starred", False)
            timestamp = email.get("timestamp", "")
            return (1 if is_important else 0, 1 if is_starred else 0, timestamp)  # More recent = higher

        sorted_emails = sorted(emails, key=email_priority, reverse=True)

        # Apply max_emails limit if specified
        if max_emails:
            sorted_emails = sorted_emails[:max_emails]

        # Estimate tokens per email (rough: ~200 tokens per email with metadata)
        estimated_tokens_per_email = 200
        max_emails_for_budget = budget // estimated_tokens_per_email

        truncated_emails = sorted_emails[:max_emails_for_budget]

        if len(truncated_emails) < original_count:
            print(
                f"⚠️ Truncated email list: {original_count} → {len(truncated_emails)} emails (budget: {budget} tokens)"
            )

        return truncated_emails, original_count, len(truncated_emails)

    def estimate_cost(self, input_tokens: int, output_tokens: int, model: str = "gpt-4o-mini") -> float:
        """
        Estimate cost for token usage.

        Args:
            input_tokens: Input token count
            output_tokens: Output token count
            model: Model name

        Returns:
            Estimated cost in USD
        """
        costs = TOKEN_COSTS_USD.get(model, TOKEN_COSTS_USD["gpt-4o-mini"])

        input_cost = (input_tokens / 1000) * costs["input"]
        output_cost = (output_tokens / 1000) * costs["output"]

        return input_cost + output_cost

    def log_usage(
        self, operation: OperationType, input_tokens: int, output_tokens: int = 0, model: str = "gpt-4o-mini"
    ) -> None:
        """
        Log token usage for operation.

        Args:
            operation: Operation type
            input_tokens: Input tokens used
            output_tokens: Output tokens used
            model: Model used
        """
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.operation_counts[operation] = self.operation_counts.get(operation, 0) + 1

        cost = self.estimate_cost(input_tokens, output_tokens, model)

        print(f"📊 Token usage ({operation.value}): {input_tokens} in + {output_tokens} out = ${cost:.4f}")

    def get_stats(self) -> Dict:
        """
        Get token usage statistics.

        Returns:
            Dict with usage stats
        """
        total_tokens = self.total_input_tokens + self.total_output_tokens
        total_cost = self.estimate_cost(self.total_input_tokens, self.total_output_tokens)

        return {
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "operation_counts": dict(self.operation_counts),
        }


# Global singleton instance
_token_budget_manager = TokenBudgetManager()


def get_token_budget_manager() -> TokenBudgetManager:
    """Get global token budget manager instance."""
    return _token_budget_manager
