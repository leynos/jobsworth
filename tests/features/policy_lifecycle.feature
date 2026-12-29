Feature: Evaluate grant lifecycle at one explicit instant
  Scenario: Exact expiry ends temporal eligibility
    Given a valid active grant whose review precedes its expiry
    When its lifecycle is evaluated exactly at expiry
    Then the grant is temporally ineligible with an expiry reason

  Scenario: Draft grants remain ineligible before expiry
    Given a valid draft grant evaluated between review and expiry
    When its lifecycle is evaluated between review and expiry
    Then the grant is temporally ineligible with a draft reason
