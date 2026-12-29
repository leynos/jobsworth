Feature: Inspect replacement evidence
  Scenario: A replacement changes the archive key
    Given only the original archive has a sum
    When both exact and wildcard directives apply
    Then the exact target lacks an archive checksum
