Feature: Build authenticated YouTube API client
  As a user of yt-upload
  I want to get an authenticated YouTube API client
  So that I can make YouTube Data API v3 calls

  Scenario: Build client returns a usable YouTube service object
    Given valid OAuth credentials are available
    When I call build_youtube_client with a valid config
    Then I receive a YouTube API service resource
    And the resource can call channels().list() without error

  Scenario: Build client uses get_credentials internally
    Given valid OAuth credentials are available
    When I call build_youtube_client
    Then get_credentials is called with the provided config

  Scenario: Build client propagates auth errors
    Given credentials cannot be obtained
    When I call build_youtube_client
    Then an authentication error is raised
