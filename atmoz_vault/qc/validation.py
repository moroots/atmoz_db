import hashlib

import numpy as np
import pandas as pd


class ValidationError(Exception):
    """Raised when a converted file doesn't match its original.

    On this error, the original file must be left completely untouched
    and the failure surfaced to the user — never silently swallowed
    (CLAUDE.md §4.2).
    """


def _checksum_dataframe(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=True).values.tobytes()).hexdigest()


def validate_tabular(original_df: pd.DataFrame, converted_df: pd.DataFrame) -> None:
    """Row count and decoded-value checksum must match exactly."""
    if len(original_df) != len(converted_df):
        raise ValidationError(
            f"row count mismatch: original={len(original_df)} converted={len(converted_df)}"
        )
    if _checksum_dataframe(original_df) != _checksum_dataframe(converted_df):
        raise ValidationError("decoded value checksum mismatch between original and converted data")


def _arrays_equal(a: np.ndarray, b: np.ndarray) -> bool:
    if np.issubdtype(a.dtype, np.floating) or np.issubdtype(b.dtype, np.floating):
        return np.array_equal(a, b, equal_nan=True)
    return np.array_equal(a, b)


def validate_array(original: dict, converted: dict) -> None:
    """Variable set, shape, and decoded values must match exactly."""
    if set(original.keys()) != set(converted.keys()):
        raise ValidationError(
            f"variable set mismatch: original={sorted(original)} converted={sorted(converted)}"
        )
    for name, orig_arr in original.items():
        conv_arr = converted[name]
        if np.shape(orig_arr) != np.shape(conv_arr):
            raise ValidationError(
                f"shape mismatch for '{name}': original={np.shape(orig_arr)} converted={np.shape(conv_arr)}"
            )
        if not _arrays_equal(np.asarray(orig_arr), np.asarray(conv_arr)):
            raise ValidationError(f"decoded value mismatch for variable '{name}'")
