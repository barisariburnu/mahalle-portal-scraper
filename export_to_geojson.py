import json
import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

if sys.platform == 'win32':
    from asyncio import WindowsSelectorEventLoopPolicy
    asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())

import aiohttp
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin

# Load environment variables
load_dotenv()

class NeighborhoodScraperGeoJSON:
    """
    A web scraper for extracting detailed neighborhood information from mahalleportal.com
    and exporting it to GeoJSON format.
    """
    
    def __init__(self, base_url=None, output_dir=None, request_delay=1):
        """
        Initialize the scraper with configuration.
        
        Args:
            base_url (str): Base URL for the portal. Defaults to env var BASE_URL.
            output_dir (str): Directory to save GeoJSON files. Defaults to env var OUTPUT_DIR.
            request_delay (int): Delay between requests in seconds.
        """
        self.base_url = base_url or os.getenv('BASE_URL', 'https://www.mahalleportal.com')
        self.visited_urls = set()
        self.data = {}
        self.request_delay = request_delay or int(os.getenv('REQUEST_DELAY', 1))
        self.output_dir = Path(output_dir or os.getenv('OUTPUT_DIR', 'output_geojson'))
        
    def parse_location_details(self, soup):
        """Parse detailed location information from the soup"""
        location_data = {}
        
        # Parse all tables with known headers
        known_headers = {
            'Temel Bilgiler': 'basic_info',
            'Fiziki Durum ve Riskler': 'physical_stats',
            'Gelişmişlik Göstergeleri': 'development',
            'İklim': 'climate',
            'Alanlar': 'areas'
        }
        
        for card in soup.find_all('div', class_='card'):
            header = card.find('div', class_='card-header')
            if not header:
                continue
                
            header_text = header.text.strip()
            if header_text in known_headers:
                table = card.find('table', class_='table')
                if table:
                    data = {}
                    for row in table.find_all('tr'):
                        cols = row.find_all(['th', 'td'])
                        if len(cols) == 2:
                            key = cols[0].text.strip()
                            value = cols[1].text.strip()
                            # Try to convert numeric values
                            try:
                                if ',' in value:
                                    value = float(value.replace('.', '').replace(',', '.'))
                                elif value.isdigit():
                                    value = int(value)
                            except:
                                pass
                            data[key] = value
                    location_data[known_headers[header_text]] = data
        
        # Extract coordinates from the map div
        map_div = soup.find('div', id=re.compile(r'map-\d+'))
        if map_div:
            script_tag = map_div.find_next('script')
            if script_tag and script_tag.string:
                # Find the createMap function call and extract the polygon string
                coords_match = re.search(r'createMap\([^,]+,\s*"((?:POLYGON|MULTIPOLYGON)\s*\([^"]+)"', script_tag.string)
                if coords_match:
                    location_data['geometry'] = coords_match.group(1)
                else:
                    # Try alternate pattern that might appear in the script
                    alt_match = re.search(r'(?:POLYGON|MULTIPOLYGON)\s*\(\((?:[^)]+\)){2}', script_tag.string)
                    if alt_match:
                        location_data['geometry'] = alt_match.group(0)
                    
        # Extract breadcrumb hierarchy
        breadcrumbs = []
        for crumb in soup.find_all('li', class_='breadcrumb-item'):
            if not crumb.get('class') or 'active' not in crumb['class']:
                link = crumb.find('a')
                if link:
                    breadcrumbs.append(link.text.strip())
            else:
                breadcrumbs.append(crumb.text.strip())
        location_data['hierarchy'] = breadcrumbs
        
        return location_data

    def clean_coordinates(self, coords_str):
        """Clean and parse coordinate string into list of coordinate pairs"""
        # First clean up the string by removing geometry type and extra parentheses
        coords_str = re.sub(r'^(POLYGON|MULTIPOLYGON)\s*\(\(', '', coords_str)
        coords_str = re.sub(r'\)\)$', '', coords_str)
        
        # Further clean by removing any remaining parentheses
        coords_str = coords_str.replace('(', '').replace(')', '')
        
        # Split into coordinate pairs and clean
        pairs = []
        for pair_str in coords_str.split(','):
            try:
                # Split on whitespace and filter out empty strings
                coords = [x for x in pair_str.strip().split() if x]
                if len(coords) != 2:
                    continue
                    
                x = float(coords[0])  # Longitude
                y = float(coords[1])  # Latitude
                
                # Validate coordinate ranges
                if -180 <= x <= 180 and -90 <= y <= 90:
                    pairs.append([x, y])
                else:
                    print(f"Warning: Invalid coordinate range: {x}, {y}")
            except (ValueError, IndexError) as e:
                print(f"Warning: Could not parse coordinate pair: {pair_str} - {str(e)}")
                continue
        
        return pairs

    def create_feature(self, location_data):
        """Create a GeoJSON feature from location data"""
        if not location_data:
            return None
            
        feature = {
            "type": "Feature",
            "properties": {
                "name": location_data.get('hierarchy', [])[-1] if location_data.get('hierarchy') else "Unknown",
                "basic_info": location_data.get('basic_info', {}),
                "physical_stats": location_data.get('physical_stats', {}),
                "development": location_data.get('development', {}),
                "climate": location_data.get('climate', {}),
                "areas": location_data.get('areas', {})
            }
        }
        
        # Add geometry if exists
        if location_data.get('geometry'):
            coordinates = self.clean_coordinates(location_data['geometry'])
            if coordinates:
                feature["geometry"] = {
                    "type": "Polygon",
                    "coordinates": [coordinates]
                }
            else:
                feature["geometry"] = None
        else:
            feature["geometry"] = None
            
        return feature

    async def crawl(self, start_url):
        """
        Crawl through all districts and neighborhoods from the start URL.
        
        Args:
            start_url (str): The URL to start crawling from (e.g., city page)
        """
        async with aiohttp.ClientSession() as session:
            # First get the main page
            html = await self.fetch_page(session, start_url)
            if not html:
                print(f"Failed to fetch start URL: {start_url}")
                return
                
            # Process main page
            soup = BeautifulSoup(html, 'html.parser')
            city_name = start_url.split('/')[-1].upper()
            self.data[city_name] = self.parse_location_details(soup)
            
            # Get district links
            district_links = self.extract_links(html, self.base_url)
            print(f"Found {len(district_links)} districts")
            
            # Process each district
            for district_url, district_name in district_links:
                print(f"\nProcessing district: {district_name}")
                
                # Get district page
                district_html = await self.fetch_page(session, district_url)
                if not district_html:
                    continue
                    
                # Process district
                district_soup = BeautifulSoup(district_html, 'html.parser')
                self.data[district_name] = self.parse_location_details(district_soup)
                
                # Get neighborhood links
                neighborhood_links = self.extract_links(district_html, self.base_url)
                print(f"  Found {len(neighborhood_links)} neighborhoods")
                
                # Process each neighborhood
                for neighborhood_url, neighborhood_name in neighborhood_links:
                    print(f"  Processing neighborhood: {neighborhood_name}")
                    
                    # Get neighborhood page
                    neighborhood_html = await self.fetch_page(session, neighborhood_url)
                    if not neighborhood_html:
                        continue
                        
                    # Process neighborhood
                    neighborhood_soup = BeautifulSoup(neighborhood_html, 'html.parser')
                    self.data[neighborhood_name] = self.parse_location_details(neighborhood_soup)
                    
                # Rate limiting between districts
                await asyncio.sleep(self.request_delay)

    async def fetch_page(self, session, url):
        """Fetch a page with rate limiting and retries"""
        if url in self.visited_urls:
            return None
            
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    self.visited_urls.add(url)
                    return await response.text()
                else:
                    print(f"Error fetching {url}: Status {response.status}")
                    return None
        except Exception as e:
            print(f"Error fetching {url}: {str(e)}")
            return None

    def extract_links(self, html, base_url):
        """Extract district and neighborhood links from a page"""
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        # Find the card containing links
        cards = soup.find_all('div', class_='card')
        for card in cards:
            header = card.find('div', class_='card-header')
            if header and ('İLÇELER' in header.text or 'MAHALLELER' in header.text):
                for link in card.find_all('a', class_='list-group-item'):
                    href = link.get('href')
                    if href:
                        full_url = urljoin(base_url, href)
                        links.append((full_url, link.text.strip()))
        
        return links

    def save_geojson_files(self):
        """Save all scraped data as GeoJSON files"""
        self.output_dir.mkdir(exist_ok=True)
        
        # Save each location as a separate GeoJSON file
        for location_name, location_data in self.data.items():
            feature = self.create_feature(location_data)
            if feature:
                # Get the hierarchy to create the filename
                hierarchy = location_data.get('hierarchy', [])
                if len(hierarchy) >= 3:  # Must have at least il_ilce_mahalle
                    # Remove any problematic characters and convert to lowercase
                    clean_names = [self._clean_filename(name) for name in hierarchy[-3:]]
                    filename = f"{'_'.join(clean_names)}.geojson"
                    
                    feature_collection = {
                        "type": "FeatureCollection",
                        "features": [feature]
                    }
                    
                    filepath = self.output_dir / filename
                    print(f"Saving: {filepath}")
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(feature_collection, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ Saved {len(self.data)} GeoJSON files to {self.output_dir}")

    def _clean_filename(self, name):
        """Clean a string to be used as a filename"""
        # Convert to lowercase and replace spaces with underscores
        clean = name.lower().replace(' ', '_')
        # Remove any characters that aren't alphanumeric, underscore, or hyphen
        clean = re.sub(r'[^\w\-]', '', clean)
        return clean

async def main():
    """Main function to run the scraper"""
    # Get city to scrape from env or default to bursa
    start_city = os.getenv('START_CITY', 'bursa').lower()
    base_url = os.getenv('BASE_URL', 'https://www.mahalleportal.com')
    
    # Initialize scraper
    scraper = NeighborhoodScraperGeoJSON()
    
    # Start crawling
    start_url = f"{base_url}/{start_city}"
    print(f"Starting GeoJSON scraper for: {start_url}")
    print(f"Output directory: {scraper.output_dir}")
    
    await scraper.crawl(start_url)
    
    # Save GeoJSON files
    scraper.save_geojson_files()
    
    print("\n✅ Scraping and export completed!")

if __name__ == "__main__":
    asyncio.run(main())