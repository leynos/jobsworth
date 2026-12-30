Feature: Coherent central authority
  Scenario: Last ledger is invalid
    Given a valid index referencing an invalid final ledger
    When the authority snapshot is acquired
    Then no usable snapshot is published
