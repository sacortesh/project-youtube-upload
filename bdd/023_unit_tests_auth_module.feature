Feature: Unit tests — auth module
  The auth module must have passing unit tests covering OAuth flow,
  token management, and YouTube client construction.

  Scenario: Token load from file
    Given a valid token.json exists on disk
    When get_credentials() is called
    Then credentials are loaded without running the OAuth flow

  Scenario: Token refresh when expired
    Given an expired token.json with a refresh token
    When get_credentials() is called
    Then the credentials are refreshed and saved back to disk

  Scenario: Fallback to full OAuth flow when no token
    Given no token.json exists
    When get_credentials() is called
    Then the full OAuth consent flow runs and returns new credentials

  Scenario: build_youtube_client returns a Resource
    Given valid credentials can be obtained
    When build_youtube_client() is called
    Then it returns a YouTube API v3 service resource
