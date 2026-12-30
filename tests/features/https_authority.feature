Feature: Direct HTTPS policy acquisition
  Scenario: A live authority moves and then becomes unavailable
    Given a verified TLS origin with two successive Git revisions
    When the runner acquires both revisions over HTTPS
    Then each selection matches its local Git snapshot
    And a live outage refuses both cached revisions
    And the earlier explicit pin remains usable offline with delayed revocation
