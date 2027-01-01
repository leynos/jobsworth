Feature: Binding a Cargo graph to its capture

  Scenario: Distinguish two releases with identical names and versions
    Given a captured workspace with two sources for the same release
    When binding the selected workspace
    Then each source has a distinct leaf in the graph

  Scenario: Reusing the same bytes across platforms
    Given a captured workspace with two sources for the same release
    When binding for a different platform
    Then ancestry evidence is unknown
