Feature: Configuration execution coverage

  Scenario Outline: Selected checks need execution
    Given a required configuration check
    When its recorded outcome is <state>
    Then its execution coverage is <coverage>

    Examples:
      | state   | coverage |
      | passed  | complete |
      | failed  | complete |
      | skipped | partial  |
