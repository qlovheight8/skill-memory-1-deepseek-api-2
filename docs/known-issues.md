# Known Issues

- Docker is not installed. It is optional because MySQL 8 is installed directly on Windows.
- MySQL project database setup requires the locally configured root password. Run
  `.\scripts\setup_mysql.ps1` and enter it at the secure prompt.
- The configured DeepSeek API key reaches the official API, but the account currently returns
  HTTP 402 Payment Required. Add balance before real generation acceptance.
- Until MySQL setup is completed, the project continues to use SQLite through `.env`.
