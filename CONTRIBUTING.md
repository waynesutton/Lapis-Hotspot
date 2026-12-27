# Contributing

1. Agent: Use synthetic profiles, fake NetworkManager calls and a disposable home. Never copy live settings, credentials, recordings or device screenshots into fixtures.
2. Agent: Add a regression test for the change. Run the test suite described in the README, plus sh -n install.sh and sh -n manage. Check all distributed files, including hidden files, for private data.
3. Agent: Describe the intended behavior, security impact and limitations. State which tests used physical hardware. Never describe a mocked connection as a live success.
