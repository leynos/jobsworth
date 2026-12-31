Feature: Historical package publication
  Scenario: An accepted decision survives a later expiry
    Given a retained package decision before expiry
    When the same occurrence is evaluated at exact expiry
    Then both records replay independently under one occurrence identifier
