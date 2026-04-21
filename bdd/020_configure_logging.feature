Feature: Logging configuration
  Logging uses Python's logging module at INFO by default,
  DEBUG when --verbose is passed, all going to stderr.
  Stdout is reserved for machine-parseable output only.

  Scenario: Default logging level is INFO
    Given the CLI is invoked without --verbose
    When the logging system is configured
    Then the root logger level is INFO
    And log output goes to stderr
    And log messages are formatted as "[LEVEL] message"

  Scenario: Verbose flag enables DEBUG logging
    Given the CLI is invoked with --verbose
    When the logging system is configured
    Then the root logger level is DEBUG
    And log output goes to stderr

  Scenario: Stdout contains only machine-parseable output
    Given a successful single video upload
    Then stdout contains only the video URL
    And stderr contains log messages with "[INFO]" prefix
