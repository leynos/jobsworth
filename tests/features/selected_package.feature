Feature: Binding acquired policy to package evidence

  Scenario: Withdrawing one overlapping grant preserves the other
    Given a Git revision with two overlapping package grants
    When the repository withdraws only the first grant
    Then the other grant still authorizes the occurrence
