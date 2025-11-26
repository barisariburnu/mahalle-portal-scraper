# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned Features
- Support for multiple cities in a single run
- CSV export option
- Progress bar for long-running scrapes
- Automated tests
- Docker support
- CLI arguments support
- Retry mechanism for failed requests
- Incremental updates (only fetch new/changed data)

## [1.0.0] - 2025-11-26

### Added
- Initial release of MahallePortal Scraper
- Asynchronous web scraping using `aiohttp`
- PostgreSQL/PostGIS export with `export_to_postgresql.py`
- GeoJSON export with `export_to_geojson.py`
- Environment variable configuration support via `.env` file
- Comprehensive data extraction:
  - Basic neighborhood information (name, population, postal codes)
  - Geographic data with WGS84 coordinates
  - Physical conditions and risk indicators
  - Climate information
  - Demographic statistics (marital status, education)
  - Development indicators (income, banking, infrastructure)
  - Area usage statistics
  - Expense ratios
- PostgreSQL schema with PostGIS support (`script.sql`)
- Rate limiting to respect website resources
- Duplicate detection and update capability
- Cross-platform support (Windows, Linux, macOS)
- Comprehensive documentation:
  - README.md with installation and usage instructions
  - CONTRIBUTING.md with development guidelines
  - LICENSE (GNU GPL v3.0)
  - .env.example for easy configuration

### Technical Details
- Python 3.8+ compatibility
- Dependencies:
  - aiohttp 3.10.10
  - beautifulsoup4 4.12.3
  - asyncio 3.4.3
  - psycopg-binary 3.2.3
  - python-dotenv 1.0.0

### Configuration
- Configurable base URL
- Configurable start city
- Configurable database connection
- Configurable output directory
- Configurable request delay for rate limiting

[Unreleased]: https://github.com/barisariburnu/mahalle-portal-scraper/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/barisariburnu/mahalle-portal-scraper/releases/tag/v1.0.0
