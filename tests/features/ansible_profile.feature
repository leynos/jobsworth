Feature: Attribute static playbook checks
  Scenario: Failed checks count as execution
    Given an admitted playbook with one failed check
    Then the failure keeps its exact playbook identity and pointer
