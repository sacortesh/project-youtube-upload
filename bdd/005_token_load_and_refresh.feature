Feature: Token load and auto-refresh
  As a user who has already authenticated once
  I want the tool to reuse and refresh my saved token
  So I don't have to re-consent every run

  Scenario: Load existing valid token from disk
    Given a valid token file exists at the configured path
    When I call get_credentials
    Then the credentials are loaded from the file
    And the OAuth consent flow is not triggered

  Scenario: Auto-refresh an expired token
    Given an expired token file exists at the configured path
    When I call get_credentials
    Then the token is refreshed via the Google auth library
    And the refreshed token is saved back to disk
    And the OAuth consent flow is not triggered

  Scenario: Fall back to full OAuth flow when no token exists
    Given no token file exists at the configured path
    When I call get_credentials
    Then the full OAuth consent flow is triggered
    And the new token is saved to disk
