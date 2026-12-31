Feature: Replay one trusted retained decision
  Scenario: Explain a rejected occurrence without exposing supporting documents
    Given a retained decision with private supporting documents
    When I explain it by trusted record digest
    Then the private output matches the original rejected decision byte for byte
