from dataclasses import dataclass
from functools import lru_cache

import tiktoken

ENCODING_NAME = "cl100k_base"


@lru_cache(maxsize=1)
def get_encoder() -> tiktoken.Encoding:
    # Building the encoder parses the BPE ranks; do it once per process.
    return tiktoken.get_encoding(ENCODING_NAME)


@dataclass(frozen=True)
class CompressionStats:
    original_tokens: int
    compressed_tokens: int
    saved_tokens: int
    reduction_pct: float


class TokenProfiler:
    def count(self, text: str) -> int:
        # Source files may legitimately contain "<|endoftext|>"; don't raise on it.
        return len(get_encoder().encode(text, disallowed_special=()))

    def stats(self, original_tokens: int, compressed_tokens: int) -> CompressionStats:
        saved = original_tokens - compressed_tokens
        pct = 100.0 * saved / original_tokens if original_tokens else 0.0
        return CompressionStats(original_tokens, compressed_tokens, saved, pct)

    def compare(self, original: str, compressed: str) -> CompressionStats:
        return self.stats(self.count(original), self.count(compressed))
