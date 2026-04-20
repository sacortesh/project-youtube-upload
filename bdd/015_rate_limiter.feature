Feature: Rate limiter
  Enforce a minimum interval between consecutive uploads.

  Scenario: Consecutive calls are spaced by the configured interval
    Given a RateLimiter with a 60-second interval
    When two uploads are triggered back to back
    Then the second upload starts at least 60 seconds after the first

  Scenario: No wait when enough time has already elapsed
    Given a RateLimiter with a 60-second interval
    And more than 60 seconds have passed since the last upload
    When the next upload is triggered
    Then it starts immediately without sleeping

  Scenario: Wait is only the remaining time
    Given a RateLimiter with a 60-second interval
    And 45 seconds have passed since the last upload
    When the next upload is triggered
    Then it sleeps for approximately 15 seconds before proceeding
