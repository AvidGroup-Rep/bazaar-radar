# Bounded Self-Improving Learning Brain (`<= 100 MB`)

Bazaar Radar learns continuously from live commerce verifications **without unbounded log growth, PII storage, or prompt-poisoning attacks**.

## Storage Invariant (`< 50 MB` Target, `< 100 MB` Hard Ceiling)

Even under **10 million annual commerce events**, total SQLite WAL disk footprint stays bounded via four mechanisms:

| Table | Bounds & Retention | Storage Complexity |
| :--- | :--- | :--- |
| `ephemeral_events` | **48-hour hard TTL** (`expires_at`), zero PII (one-way SHA-256 `actor_hash`), purged + `PRAGMA incremental_vacuum` by `SleepTimeConsolidator` | `O(48h active window)` |
| `seller_trust_compact` | One `O(1)` Beta-Binomial row per `seller_key` (`alpha_verified`, `beta_mismatch`, `total_checks`, `last_consolidated_at`) | `O(sellers)` |
| `slop_fingerprints` | Hard-capped at **`500,000` rows** via LRU eviction on `last_seen_at` (~20 MB max) | `<= 20 MB` |
| `learned_synonym_candidates` | Compact mapping table with distinct-actor join table | `< 1 MB` |

## Deterministic Bayesian Seller Trust (`H = 45` Days)

When a live destination check completes, trust updates deterministically in `O(1)`:

- Decay factor: $\lambda = 2^{-\Delta d / 45}$
- Verified match ($w_{\text{match}} = 1.0$): $\alpha_{\text{new}} = \max(2.0, \lambda \cdot \alpha_{\text{old}}) + 1.0$
- Mismatch ($w_{\text{mismatch}} = 2.5$): $\beta_{\text{new}} = \max(2.0, \lambda \cdot \beta_{\text{old}}) + 2.5$
- Score: $\text{TruthScore} = \alpha_{\text{new}} / (\alpha_{\text{new}} + \beta_{\text{new}})$

Asymmetric penalties (`2.5` vs `1.0`) ensure deceptive pricing drops trust quickly, while the 45-day half-life lets reformed merchants recover organically.

## Anti-Poisoning Quorum (`distinct_actors >= 5`)

`SleepTimeConsolidator` (`uv run bazaar-radar consolidate`) **never** promotes a colloquial synonym from a single session or bot burst. A candidate transitions from `pending` to `promoted` **only** when `distinct_actors >= 5` independent SHA-256 hashed sessions report the same `(locale, colloquial_term, canonical_term)` triple.

## Gated `DSPy` Calibration (`max_versions = 3`)

Optional `DspyPromptOptimizer` candidates are only activated and persisted to versioned JSON files (retaining the newest 3 versions) if they:
1. Pass the **50-case multilingual Golden Calibration Suite** (`25 fa + 25 en`), and
2. Pass the **Zero-Bias Ranking Regression Gate** (proving `is_affiliated_marketplace` and `sponsored` flags never alter offer rank).
