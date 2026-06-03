"""
Balance continuity validation for transactions.

Validates that running balances match debit/credit arithmetic.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.services.standardization.normalizer import NormalizedTransaction

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of balance continuity validation."""
    is_valid: bool
    error_count: int = 0
    error_indices: list[int] = field(default_factory=list)
    confidence: float = 1.0
    details: str = ""


def validate_balance_continuity(transactions: list[NormalizedTransaction]) -> ValidationResult:
    """
    Validate that running balance matches debit/credit arithmetic.
    
    For each transaction, checks:
      balance_n = balance_(n-1) + credit - debit
    
    Args:
        transactions: List of normalized transactions (assumed chronologically sorted)
        
    Returns:
        ValidationResult with validity status, error count, affected indices, and confidence score.
        If confidence < 0.7, processing continues with warning logged.
    """
    if not transactions:
        return ValidationResult(
            is_valid=True,
            error_count=0,
            error_indices=[],
            confidence=1.0,
            details="No transactions to validate",
        )
    
    error_indices: list[int] = []
    errors_found: list[tuple[int, float, float]] = []
    
    for i in range(1, len(transactions)):
        curr = transactions[i]
        prev = transactions[i - 1]
        
        # Skip if either balance is None
        if prev.balance is None or curr.balance is None:
            continue
        
        # Calculate expected balance
        expected_balance = prev.balance + curr.credit - curr.debit
        actual_balance = curr.balance
        
        # Allow small floating-point rounding differences (up to 0.01)
        difference = abs(expected_balance - actual_balance)
        if difference > 0.01:
            error_indices.append(i)
            errors_found.append((i, expected_balance, actual_balance))
    
    error_count = len(error_indices)
    
    if error_count == 0:
        return ValidationResult(
            is_valid=True,
            error_count=0,
            error_indices=[],
            confidence=1.0,
            details="All balances reconcile correctly",
        )
    
    # Calculate confidence score
    # If errors affect >30% of transactions, confidence drops below 0.7
    total_validatable = sum(1 for t in transactions if t.balance is not None)
    if total_validatable > 0:
        confidence = 1.0 - (error_count / total_validatable)
    else:
        confidence = 1.0
    
    # Log warnings and details
    logger.warning(
        f"Balance validation failed for {error_count}/{len(transactions)} transactions. "
        f"Confidence: {confidence:.2f}"
    )
    
    details = f"Found {error_count} balance mismatches:\n"
    for idx, expected, actual in errors_found[:5]:  # Show first 5 errors
        details += f"  Transaction {idx}: expected {expected}, got {actual}\n"
    if error_count > 5:
        details += f"  ... and {error_count - 5} more\n"
    
    # Return result with warning if confidence is too low
    is_valid = confidence >= 0.7
    if not is_valid:
        logger.warning(
            f"Balance validation confidence below 0.7 ({confidence:.2f}). "
            f"Continuing with caution."
        )
    
    return ValidationResult(
        is_valid=is_valid,
        error_count=error_count,
        error_indices=error_indices,
        confidence=confidence,
        details=details,
    )
