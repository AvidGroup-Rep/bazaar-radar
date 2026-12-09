# Compact & Unlimited Learning Brain (`v0.5.0`)

Most shopping agents either stay static forever or store raw event logs until the database blows up. Bazaar Radar distills signals nightly into compact statistical structures that stay **under 100 MB by default** — or grow without caps via `StorageLimits.unlimited()`.

## How Storage Stays Tiny
1. **`WITHOUT ROWID` Packed SQLite (`memory/sqlite_store.py`):** Stores `simhash_i64`, `epoch_s`, and ephemeral 48-hour event rows; wipes `actor_hashes_blob` to `0 bytes` immediately after a candidate passes quorum.
2. **2-Byte/Slot `CompactSlotFilter` (`memory/rolling_bloom.py`):** Tracks seen content fingerprints per category without allocating multi-hundred-MB hash tables.
   - *Single-server tuning:* When running multiple FastAPI/Taskiq workers on one machine, set `max_total_fingerprints=100_000` (`< 10 MB` RAM per worker).
3. **~2 KB Streaming `LogQuantileSketch` (`memory/price_sketch.py`):** Maintains accurate category price quantiles (`p10`, `p50`, `p90`) over millions of offers in ~2 KB per category — powering both the 10x/100x linter and the Counterfeit Price-Floor Guard (`assess_offer_authenticity`).
4. **`O(1)` Bayesian Seller Trust (`memory/bayesian_trust.py`):** Tracks every `seller_key` in just 3 numbers (`alpha`, `beta`, `last_updated`) with a **45-day half-life** so reformed sellers recover and bad sellers decay fast.
5. **Anti-Poisoning `Quorum >= 5` (`memory/sleep_consolidator.py`):** New colloquial synonyms or pattern updates are only promoted when supported by at least 5 distinct hashed actors (`actor_hash`), preventing single-actor prompt/data poisoning.

## Unlimited Growth Mode
If your deployment has ample disk and wants zero eviction caps:
```python
from bazaar_radar.memory.sqlite_store import SqliteMemoryStore, StorageLimits

store = SqliteMemoryStore("brain.db", limits=StorageLimits.unlimited())
```
