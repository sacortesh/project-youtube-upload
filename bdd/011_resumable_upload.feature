Feature: Resumable video upload
  As a user I want to upload a video to YouTube with metadata
  so that the video appears on my channel with the correct title, description, and tags.

  Scenario: Successful single video upload returns video ID
    Given a valid YouTube API client
    And a video file "video.mp4"
    And metadata with title "Test Video" and privacy "private"
    When I call upload_video with the client, video path, and metadata
    Then the upload succeeds and returns a video ID

  Scenario: Upload sends correct snippet and status to YouTube API
    Given a valid YouTube API client
    And metadata with title "My Title", description "My Desc", tags ["t1", "t2"], category "22", privacy "unlisted"
    When I call upload_video
    Then the API insert call receives snippet with title "My Title", description "My Desc", tags ["t1", "t2"], categoryId "22"
    And the API insert call receives status with privacyStatus "unlisted"
