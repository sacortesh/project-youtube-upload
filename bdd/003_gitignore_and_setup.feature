Feature: Gitignore and secrets documentation

  Scenario: Secret files are excluded by .gitignore
    Given the project has a .gitignore file
    Then the pattern "client_secret.json" is present in .gitignore
    And the pattern "token.json" is present in .gitignore
    And the pattern "config.yaml" is present in .gitignore
    And the pattern "__pycache__/" is present in .gitignore
    And the pattern ".venv/" is present in .gitignore

  Scenario: SETUP.md documents OAuth credential setup
    Given the project has a SETUP.md file
    Then SETUP.md contains instructions about "Google Cloud Console"
    And SETUP.md mentions "client_secret.json"
