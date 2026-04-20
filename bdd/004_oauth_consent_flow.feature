Feature: OAuth 2.0 consent flow
  The authenticate function obtains YouTube credentials via the OAuth consent
  flow and persists the resulting token to disk.

  Scenario: First-time authentication saves token to disk
    Given no token file exists
    When the user runs the OAuth consent flow
    Then credentials are returned with a valid access token
    And the token is saved to the configured token path

  Scenario: Authentication uses the configured client secrets path
    Given a config with client_secrets_path set to "my_secret.json"
    When the user runs the OAuth consent flow
    Then the flow reads from "my_secret.json"

  Scenario: Authentication requests the youtube.upload scope
    Given no token file exists
    When the user runs the OAuth consent flow
    Then the flow requests the "https://www.googleapis.com/auth/youtube.upload" scope
