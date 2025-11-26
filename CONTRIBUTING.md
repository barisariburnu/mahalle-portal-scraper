# Contributing to MahallePortal Scraper

First off, thank you for considering contributing to MahallePortal Scraper! It's people like you that make this tool better for everyone.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
  - [Reporting Bugs](#reporting-bugs)
  - [Suggesting Enhancements](#suggesting-enhancements)
  - [Pull Requests](#pull-requests)
- [Development Setup](#development-setup)
- [Style Guidelines](#style-guidelines)
  - [Git Commit Messages](#git-commit-messages)
  - [Python Style Guide](#python-style-guide)
  - [Documentation](#documentation)
- [Additional Notes](#additional-notes)

## Code of Conduct

This project and everyone participating in it is governed by our commitment to providing a welcoming and inspiring community for all. By participating, you are expected to uphold this standard. Please be respectful, inclusive, and constructive in all interactions.

### Our Standards

- **Be respectful** of differing viewpoints and experiences
- **Be collaborative** and work together to find the best solutions
- **Be open** to constructive feedback and learning
- **Focus on what is best** for the community and the project

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates. When you create a bug report, include as many details as possible:

**Bug Report Template:**

```markdown
**Description:**
A clear and concise description of the bug.

**To Reproduce:**
Steps to reproduce the behavior:
1. Configure with '...'
2. Run command '...'
3. See error

**Expected Behavior:**
What you expected to happen.

**Actual Behavior:**
What actually happened.

**Environment:**
- OS: [e.g., Windows 10, Ubuntu 22.04]
- Python version: [e.g., 3.10.5]
- Package versions: [run `pip freeze`]

**Additional Context:**
Any other information that might be helpful (logs, screenshots, etc.)
```

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

**Enhancement Template:**

```markdown
**Problem:**
Describe the problem this enhancement would solve.

**Proposed Solution:**
Describe your proposed solution in detail.

**Alternatives Considered:**
Describe any alternative solutions you've considered.

**Additional Context:**
Any other context, mockups, or examples.
```

### Pull Requests

1. **Fork the repository** and create your branch from `main`:
```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

2. **Make your changes** following our [style guidelines](#style-guidelines)

3. **Test your changes** thoroughly:
```bash
# Run with test data
python export_to_geojson.py
# or
python export_to_postgresql.py
```

4. **Update documentation** if needed:
   - Update README.md for user-facing changes
   - Add docstrings for new functions/classes
   - Update CHANGELOG.md

5. **Commit your changes** with clear messages:
```bash
git commit -m "feat: add support for multiple cities"
```

6. **Push to your fork**:
```bash
git push origin feature/your-feature-name
```

7. **Open a Pull Request** with:
   - Clear title and description
   - Reference to related issues (if any)
   - Screenshots/examples (if applicable)

## Development Setup

### Prerequisites

- Python 3.8+
- Git
- PostgreSQL with PostGIS (for database testing)

### Setup Steps

1. **Fork and clone**:
```bash
git clone https://github.com/YOUR-USERNAME/mahalle-portal-scraper.git
cd mahalle-portal-scraper
```

2. **Create virtual environment**:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your test configuration
```

5. **Set up test database** (optional):
```bash
createdb mahalle_test
psql -d mahalle_test -c "CREATE EXTENSION postgis;"
psql -d mahalle_test -f script.sql
```

### Running Tests

Currently, the project uses manual testing. To test your changes:

```bash
# Test GeoJSON export with a small dataset
python export_to_geojson.py

# Test PostgreSQL export
python export_to_postgresql.py

# Verify output
ls output_geojson/  # Check GeoJSON files
psql -d mahalle_test -c "SELECT COUNT(*) FROM neighborhoods;"
```

## Style Guidelines

### Git Commit Messages

Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

- **feat**: A new feature
- **fix**: A bug fix
- **docs**: Documentation only changes
- **style**: Code style changes (formatting, missing semicolons, etc.)
- **refactor**: Code changes that neither fix a bug nor add a feature
- **perf**: Performance improvements
- **test**: Adding or updating tests
- **chore**: Maintenance tasks, dependency updates, etc.

**Examples:**
```
feat: add support for exporting to CSV format
fix: handle missing geometry data gracefully
docs: update installation instructions for Windows
refactor: simplify coordinate parsing logic
```

### Python Style Guide

We follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) with some additions:

**Code Formatting:**
- Use 4 spaces for indentation (no tabs)
- Maximum line length: 100 characters (flexible for readability)
- Use blank lines to separate logical sections

**Naming Conventions:**
- Classes: `PascalCase` (e.g., `NeighborhoodScraper`)
- Functions/methods: `snake_case` (e.g., `parse_location_details`)
- Constants: `UPPER_SNAKE_CASE` (e.g., `DEFAULT_TIMEOUT`)
- Private methods: `_snake_case` (e.g., `_extract_number`)

**Docstrings:**
```python
def function_name(param1, param2):
    """
    Brief description of what the function does.
    
    Args:
        param1 (type): Description of param1
        param2 (type): Description of param2
    
    Returns:
        type: Description of return value
    
    Raises:
        ExceptionType: When this exception is raised
    """
    pass
```

**Imports:**
```python
# Standard library imports first
import json
import asyncio
from pathlib import Path

# Third-party imports second
import aiohttp
from bs4 import BeautifulSoup

# Local imports last
from .utils import helper_function
```

### Documentation

- **Code comments**: Explain *why*, not *what*
- **Docstrings**: Required for all public functions, classes, and methods
- **README updates**: For any user-facing changes
- **Inline examples**: For complex logic

## Additional Notes

### Issue and Pull Request Labels

- `bug` - Something isn't working
- `enhancement` - New feature or request
- `documentation` - Improvements or additions to documentation
- `good first issue` - Good for newcomers
- `help wanted` - Extra attention is needed
- `question` - Further information is requested
- `wontfix` - This will not be worked on

### Development Priorities

1. **Stability**: Don't break existing functionality
2. **Performance**: Be mindful of scraping speed and resource usage
3. **Documentation**: Keep docs up-to-date
4. **Compatibility**: Maintain cross-platform support

### Architecture Principles

- **Separation of concerns**: Keep scraping, parsing, and storage separate
- **Configuration over hardcoding**: Use env vars for all configurable values
- **Async first**: Use async/await for I/O operations
- **Error handling**: Fail gracefully with informative messages
- **Rate limiting**: Respect the source website

### Need Help?

- 📖 Read the [README.md](README.md)
- 💬 Open a [Discussion](../../discussions) for questions
- 🐛 Check [existing issues](../../issues)
- 📧 Contact the maintainer: [@barisariburnu](https://github.com/barisariburnu)

---

Thank you for contributing! Every contribution, no matter how small, helps make this project better. 🎉
