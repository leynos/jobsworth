Feature: Read a historical decision
  Scenario: Preserve independent reasons
    Given a recorded acceptance and rejection
    When I explain the recorded occurrence
    Then both grants and the original evidence coordinates remain visible
