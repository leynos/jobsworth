Feature: Explain policy freshness and expiry
  Scenario: Warm cache cannot hide a live outage
    Given a valid authority snapshot cached from a disposable repository
    When that authoritative repository is unavailable in live mode
    Then policy selection fails without a local-only fallback
  Scenario: A pin makes historical revocation risk explicit
    Given a valid authority snapshot cached from a disposable repository
    When a grant is removed and selection uses the original explicit commit
    Then the original grant and unchecked revocation remain visible
  Scenario: Expiry remains exact with cached policy
    Given a valid authority snapshot cached from a disposable repository
    When evaluation reaches its exact expiry instant
    Then temporal eligibility fails independently of authority selection
