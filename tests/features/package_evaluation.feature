Feature: Evaluate normalized package occurrences
  Scenario: Only the surviving exact grant accepts
    Given two matching central package grants
    When local policy withdraws one
    Then both remain visible and only the survivor matches
