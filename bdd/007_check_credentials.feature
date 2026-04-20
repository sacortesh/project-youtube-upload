Feature: Credential health-check command
  As a user of yt-upload
  I want a --check flag that verifies my YouTube credentials
  So that I can confirm my setup is working before attempting uploads

  Scenario: Successful credential check prints channel name
    Given valid YouTube credentials are configured
    And the YouTube API returns channel name "My Channel"
    When I run yt-upload --check
    Then the output contains "My Channel"
    And the output contains "Credentials OK"
    And the exit code is 0

  Scenario: Failed credential check prints actionable error
    Given YouTube credentials are invalid or missing
    When I run yt-upload --check
    Then the output contains an error message
    And the exit code is non-zero
