Feature: Project setup and CLI entry point

  Scenario: uv sync installs dependencies successfully
    Given the pyproject.toml exists with all required dependencies
    When I run "uv sync"
    Then the command exits with code 0

  Scenario: CLI entry point shows help
    Given the project is installed
    When I run "uv run yt-upload --help"
    Then the output contains "Usage"
    And the command exits with code 0

  Scenario: Package directory exists with init file
    Given the project is set up
    Then the directory "yt_upload/" exists
    And the file "yt_upload/__init__.py" exists
