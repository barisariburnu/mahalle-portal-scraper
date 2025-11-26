# MahallePortal Scraper

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

A powerful, asynchronous web scraper for extracting detailed neighborhood (mahalle) information from [MahallePortal.com](https://www.mahalleportal.com). The scraper can export data to PostgreSQL/PostGIS database or GeoJSON format, providing comprehensive demographic, geographic, and socioeconomic information about Turkish neighborhoods.

## 🌟 Features

- **Asynchronous scraping** using `aiohttp` for optimal performance
- **Dual export options**: PostgreSQL/PostGIS or GeoJSON
- **Comprehensive data extraction**:
  - Basic information (population, street count, postal codes)
  - Geographic data with PostGIS geometry support
  - Physical conditions and risks (earthquake zones, elevations, fault lines)
  - Climate information (temperature, precipitation)
  - Demographics (marital status, education levels)
  - Development indicators (income, savings, infrastructure)
  - Area usage statistics
  - Expense ratios
- **Configurable** via environment variables
- **Rate limiting** to respect website resources
- **Resume capability** with duplicate detection
- **Cross-platform** support (Windows, Linux, macOS)

## 📋 Table of Contents

- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Export to PostgreSQL](#export-to-postgresql)
  - [Export to GeoJSON](#export-to-geojson)
- [Database Schema](#database-schema)
- [Data Fields](#data-fields)
- [Examples](#examples)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgments](#acknowledgments)

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- PostgreSQL with PostGIS extension (for database export)
- pip (Python package manager)

### Steps

1. **Clone the repository**:
```bash
git clone https://github.com/barisariburnu/mahalle-portal-scraper.git
cd mahalle-portal-scraper
```

2. **Create a virtual environment** (recommended):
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

4. **Set up PostgreSQL** (if using database export):
```bash
# Create database and enable PostGIS
createdb mahalle_db
psql -d mahalle_db -c "CREATE EXTENSION postgis;"

# Run the schema script
psql -d mahalle_db -f script.sql
```

## ⚙️ Configuration

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Database Configuration (for PostgreSQL export)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=mahalle_db
DB_USER=postgres
DB_PASSWORD=your_password

# Scraper Configuration
BASE_URL=https://www.mahalleportal.com
START_CITY=bursa

# Output Configuration (for GeoJSON export)
OUTPUT_DIR=output_geojson

# Rate Limiting (delay in seconds between requests)
REQUEST_DELAY=1
```

### Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL host address | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `mahalle_db` |
| `DB_USER` | Database user | `postgres` |
| `DB_PASSWORD` | Database password | *(required)* |
| `BASE_URL` | MahallePortal base URL | `https://www.mahalleportal.com` |
| `START_CITY` | City to scrape (lowercase) | `bursa` |
| `OUTPUT_DIR` | GeoJSON output directory | `output_geojson` |
| `REQUEST_DELAY` | Delay between requests (seconds) | `1` |

## 📖 Usage

### Export to PostgreSQL

Extract neighborhood data and store it in a PostgreSQL database with spatial support:

```bash
python export_to_postgresql.py
```

The script will:
1. Connect to your PostgreSQL database
2. Crawl the specified city's districts and neighborhoods
3. Extract all available data
4. Insert or update records in the `neighborhoods` table
5. Store geometries in PostGIS format

**Output example:**
```
Starting scraper for: https://www.mahalleportal.com/bursa
Database: mahalle_db@localhost
Found 17 districts

Processing district: Nilüfer
  Found 87 neighborhoods
  Processing neighborhood: Alaaddinbey
  Inserted: Alaaddinbey
  Processing neighborhood: Altınşehir
  Updated: Altınşehir
...
✅ Scraping completed!
```

### Export to GeoJSON

Export neighborhood data as individual GeoJSON files:

```bash
python export_to_geojson.py
```

The script will:
1. Crawl the specified city's districts and neighborhoods
2. Extract all available data including geometries
3. Save each neighborhood as a separate GeoJSON file
4. Files are saved to the `OUTPUT_DIR` directory

**Output example:**
```
Starting GeoJSON scraper for: https://www.mahalleportal.com/bursa
Output directory: output_geojson
Found 17 districts

Processing district: Nilüfer
  Found 87 neighborhoods
  Processing neighborhood: Alaaddinbey
Saving: output_geojson/bursa_nilufer_alaaddinbey.geojson
...
✅ Saved 87 GeoJSON files to output_geojson
```

## 🗄️ Database Schema

The PostgreSQL table structure includes:

```sql
CREATE TABLE neighborhoods (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    province VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    postal_code VARCHAR(5),
    geom GEOMETRY(GEOMETRY, 4326),
    
    -- Demographics, climate, development indicators, etc.
    ...
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

See [`script.sql`](script.sql) for the complete schema.

## 📊 Data Fields

### Basic Information
- Name, province, district, postal code
- Population (total, male, female)
- Population density
- Street count
- Residential and business unit counts

### Geographic Data
- Polygon/MultiPolygon geometry (WGS84)
- Elevation (min, max, average)
- Distance to fault lines
- Distance to airport

### Physical Conditions & Risks
- Earthquake acceleration (PGA 475)
- Ground disorder degree and ratio
- Gas station count

### Climate
- Average, minimum temperature
- Rain and snow precipitation

### Demographics
- Marital status distribution
- Education levels
- Registered cities (origin data)

### Development Indicators
- Monthly income and savings
- Bank branches and ATM counts
- Pharmacy count
- Land value
- Development group classification

### Area Usage (square meters)
- Residential, commercial, agricultural
- Green spaces, water, nature
- Transportation infrastructure
- Mining & construction, sports

### Expense Ratios (percentages)
- Food, housing, transportation
- Health, education, entertainment
- Clothing, communication, etc.

## 💡 Examples

### Scrape a Different City

```bash
# Edit .env
START_CITY=istanbul

# Run the scraper
python export_to_postgresql.py
```

### Query Spatial Data

```sql
-- Find neighborhoods within 5km of a point
SELECT name, province, district
FROM neighborhoods
WHERE ST_DWithin(
    geom::geography,
    ST_SetSRID(ST_MakePoint(29.0, 40.0), 4326)::geography,
    5000
);

-- Calculate total population by district
SELECT district, SUM(total_population) as total_pop
FROM neighborhoods
WHERE province = 'Bursa'
GROUP BY district
ORDER BY total_pop DESC;
```

### Load GeoJSON in QGIS or Other GIS Software

1. Open QGIS
2. Layer → Add Layer → Add Vector Layer
3. Navigate to `output_geojson` directory
4. Select GeoJSON files
5. Analyze and visualize the data

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details on:
- Code of Conduct
- Development setup
- Submitting pull requests
- Reporting issues

## 📝 License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Data source: [MahallePortal.com](https://www.mahalleportal.com)
- Built with:
  - [aiohttp](https://docs.aiohttp.org/) - Asynchronous HTTP client
  - [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/) - HTML parsing
  - [psycopg](https://www.psycopg.org/) - PostgreSQL adapter
  - [PostGIS](https://postgis.net/) - Spatial database extension

## ⚠️ Disclaimer

This scraper is intended for educational and research purposes. Please:
- Respect the website's robots.txt and terms of service
- Use appropriate rate limiting (default: 1 second delay)
- Do not overload the server with requests
- Verify data accuracy for critical applications

## 📧 Contact

- **Author**: Barış Arıburnu
- **GitHub**: [@barisariburnu](https://github.com/barisariburnu)

---

**Star ⭐ this repository if you find it helpful!**
