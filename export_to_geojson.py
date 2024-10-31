import json
import asyncio
from pathlib import Path
import aiohttp
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin

class BursaScraper:
    def __init__(self, base_url="https://www.mahalleportal.com"):
        self.base_url = base_url
        self.visited_urls = set()
        self.data = {}
        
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
                "name": location_data.get('hierarchy', [])[-1],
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
        """Crawl through all districts and neighborhoods"""
        async with aiohttp.ClientSession() as session:
            # First get the main page
            html = await self.fetch_page(session, start_url)
            if not html:
                return
                
            # Process main page
            soup = BeautifulSoup(html, 'html.parser')
            self.data['BURSA'] = self.parse_location_details(soup)
            
            # Get district links
            district_links = self.extract_links(html, self.base_url)
            
            # Process each district
            for district_url, district_name in district_links:
                print(f"Processing district: {district_name}")
                
                # Get district page
                district_html = await self.fetch_page(session, district_url)
                if not district_html:
                    continue
                    
                # Process district
                district_soup = BeautifulSoup(district_html, 'html.parser')
                self.data[district_name] = self.parse_location_details(district_soup)
                
                # Get neighborhood links
                neighborhood_links = self.extract_links(district_html, self.base_url)
                
                # Process each neighborhood
                for neighborhood_url, neighborhood_name in neighborhood_links:
                    print(f"Processing neighborhood: {neighborhood_name}")
                    
                    # Get neighborhood page
                    neighborhood_html = await self.fetch_page(session, neighborhood_url)
                    if not neighborhood_html:
                        continue
                        
                    # Process neighborhood
                    neighborhood_soup = BeautifulSoup(neighborhood_html, 'html.parser')
                    self.data[neighborhood_name] = self.parse_location_details(neighborhood_soup)
                    
                # Rate limiting
                await asyncio.sleep(1)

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

async def main():
    # Initialize scraper
    scraper = BursaScraper()
    
    # Start crawling from Bursa page
    await scraper.crawl('https://www.mahalleportal.com/bursa')
    
    # Save data to GeoJSON files
    output_dir = Path("bursa_geojson")
    output_dir.mkdir(exist_ok=True)
    
    # Save each location as a separate GeoJSON file
    for location_name, location_data in scraper.data.items():
        feature = scraper.create_feature(location_data)
        if feature:
            # Get the hierarchy to create the filename
            hierarchy = location_data.get('hierarchy', [])
            if len(hierarchy) >= 3:  # Must have at least il_ilce_mahalle
                # Remove any problematic characters and convert to lowercase
                clean_names = [name.lower().replace(' ', '_') for name in hierarchy[-3:]]
                filename = f"{'_'.join(clean_names)}.geojson"
                
                feature_collection = {
                    "type": "FeatureCollection",
                    "features": [feature]
                }
                
                filepath = output_dir / filename
                print(f"Saving: {filepath}")
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(feature_collection, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    asyncio.run(main())