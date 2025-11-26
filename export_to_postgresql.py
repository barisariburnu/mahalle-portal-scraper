import json
import asyncio
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

if sys.platform == 'win32':
    from asyncio import WindowsSelectorEventLoopPolicy
    asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())

import aiohttp
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin
import psycopg
from datetime import datetime

# Load environment variables
load_dotenv()

class NeighborhoodScraper:
    """
    A web scraper for extracting detailed neighborhood information from mahalleportal.com
    and storing it in a PostgreSQL database with PostGIS support.
    """
    
    def __init__(self, base_url=None, db_config=None, request_delay=1):
        """
        Initialize the scraper with configuration.
        
        Args:
            base_url (str): Base URL for the portal. Defaults to env var BASE_URL.
            db_config (dict): Database configuration. Defaults to env vars.
            request_delay (int): Delay between requests in seconds.
        """
        self.base_url = base_url or os.getenv('BASE_URL', 'https://www.mahalleportal.com')
        self.visited_urls = set()
        self.data = {}
        self.request_delay = request_delay or int(os.getenv('REQUEST_DELAY', 1))
        
        # Database configuration from env or parameter
        if db_config:
            self.db_config = db_config
        else:
            self.db_config = {
                'host': os.getenv('DB_HOST', 'localhost'),
                'port': os.getenv('DB_PORT', '5432'),
                'dbname': os.getenv('DB_NAME', 'mahalle_db'),
                'user': os.getenv('DB_USER', 'postgres'),
                'password': os.getenv('DB_PASSWORD', '')
            }

    def parse_location_details(self, soup):
        """Parse detailed location information from the soup"""
        location_data = {}
        
        # Extract coordinates from the map div
        map_div = soup.find('div', id=re.compile(r'map-\d+'))
        if map_div:
            script_tag = map_div.find_next('script')
            if script_tag and script_tag.string:
                # Find the createMap function call and extract the polygon string
                coords_match = re.search(r'createMap\([^,]+,\s*"((?:POLYGON|MULTIPOLYGON)\s*\([^"]+)"', script_tag.string)
                if coords_match:
                    location_data['geom'] = coords_match.group(1)
                else:
                    # Try alternate pattern that might appear in the script
                    alt_match = re.search(r'(?:POLYGON|MULTIPOLYGON)\s*\(\((?:[^)]+\)){2}', script_tag.string)
                    if alt_match:
                        location_data['geom'] = alt_match.group(0)

        # Basic Information
        basic_info = self._parse_table_by_header(soup, 'Temel Bilgiler')
        if basic_info:
            location_data.update({
                'name': basic_info.get('Adı'),
                'province': basic_info.get('Bağlı Olduğu İl'),
                'district': basic_info.get('Bağlı Olduğu İlçe'),
                'postal_code': basic_info.get('Posta Kodu', '').replace('.', ''),
                'street_count': self._extract_number(basic_info.get('Sokak Sayısı', 0)),
                'population_density': self._extract_number(basic_info.get('Nüfus Yoğunluğu (kişi/km2)', 0)),
                'business_license_count': self._extract_number(basic_info.get('İşyeri Ruhsatlı Bağımsız Sayısı', 0)),
                'residential_unit_count': self._extract_number(basic_info.get('Konut Ruhsatlı Daire Sayısı', 0)),
                'total_population': self._extract_number(basic_info.get('Toplam Nüfus', 0)),
                'male_population': self._extract_number(basic_info.get('Erkek Nüfusu', 0)),
                'female_population': self._extract_number(basic_info.get('Kadın Nüfusu', 0))
            })

        # Area Usage
        areas = self._parse_chart_data(soup, "Alanlar")
        if areas:
            location_data.update({
                'area_mining_construction': self._extract_number(areas.get('Maden & İnşaat', 0)),
                'area_nature': self._extract_number(areas.get('Doga', 0)),
                'area_sports': self._extract_number(areas.get('Spor', 0)),
                'area_water': self._extract_number(areas.get('Su', 0)),
                'area_agriculture': self._extract_number(areas.get('Tarım', 0)),
                'area_transportation': self._extract_number(areas.get('Yol & Havaalanı & Liman', 0)),
                'area_residential': self._extract_number(areas.get('Konut', 0)),
                'area_commercial': self._extract_number(areas.get('Üretim-Ticaret', 0)),
                'area_green': self._extract_number(areas.get('Yeşil Alan', 0))
            })
        
        # Physical Condition and Risks
        physical_risks = self._parse_table_by_header(soup, 'Fiziki Durum ve Riskler')
        if physical_risks:
            location_data.update({
                'earthquake_pga475': self._extract_number(physical_risks.get('Deprem ivme hızı -PGA 475', 0)),
                'ground_disorder_degree': self._extract_number(physical_risks.get('Zemin Bozukluk Derecesi -4', 0)),
                'ground_disorder_ratio': self._extract_number(physical_risks.get('Bozuk Zemin Oranı', 0)),
                'gas_station_count': self._extract_number(physical_risks.get('Benzinlik Sayısı', 0)),
                'airport_distance': self._extract_number(physical_risks.get('BURSA YUNUSELİ HAVAALANI Mesafesi -m', 0)),
                'fault_line_distance': self._extract_number(physical_risks.get('Fay Hattına Mesafe- m', 0)),
                'min_elevation': self._extract_number(physical_risks.get('En Düşük Rakım-m', 0)),
                'max_elevation': self._extract_number(physical_risks.get('En Yüksek Rakım-m', 0)),
                'avg_elevation': self._extract_number(physical_risks.get('Ortalama Rakım-m', 0))
            })

        # Climate Information
        climate = self._parse_table_by_header(soup, 'İklim')
        if climate:
            location_data.update({
                'avg_temperature': self._extract_number(climate.get('Ort Sıcaklık-°C', 0)),
                'min_temperature': self._extract_number(climate.get('Min Sıcaklık-°C', 0)),
                'rain_precipitation': self._extract_number(climate.get('Yağmur yağış miktarı-cm/gün', 0)),
                'snow_precipitation': self._extract_number(climate.get('Kar yağış miktarı-cm/gün', 0))
            })

        # Marital Status
        marital = self._parse_chart_data(soup, "Medeni hal")
        if marital:
            location_data.update({
                'marital_divorced': self._extract_number(marital.get('Boşanmış', 0)),
                'marital_widowed': self._extract_number(marital.get('Eşi ölen', 0)),
                'marital_married': self._extract_number(marital.get('Evli', 0)),
                'marital_single': self._extract_number(marital.get('Hiç evlenmeyen', 0))
            })

        # Education Status
        education = self._parse_chart_data(soup, "Eğitim durumu")
        if education:
            location_data.update({
                'education_other': self._extract_number(education.get('Diğer', 0)),
                'education_primary': self._extract_number(education.get('İlkokul', 0)),
                'education_middle': self._extract_number(education.get('Ortaokul', 0)),
                'education_high': self._extract_number(education.get('Lise', 0)),
                'education_bachelor': self._extract_number(education.get('Lisans', 0)),
                'education_master': self._extract_number(education.get('Yüksek', 0)),
                'education_phd': self._extract_number(education.get('Doktora', 0))
            })
            
        # Registration Information (Kütük)
        registration_info = self._parse_table_by_header(soup, 'Kütük')
        if registration_info:
            registration_data = {}
            for key, value in registration_info.items():
                if 'İL' != key:
                    registration_data[key] = value
            location_data['registered_cities'] = json.dumps(registration_data)

        # Development Groups
        dev_groups = self._parse_chart_data(soup, "Gelişmişlik Grupları")
        if dev_groups:
            location_data.update({
                'development_group_a': self._extract_number(dev_groups.get('A GRUBU', 0)),
                'development_group_b': self._extract_number(dev_groups.get('B GRUBU', 0)),
                'development_group_c': self._extract_number(dev_groups.get('C GRUBU', 0)),
                'development_group_d': self._extract_number(dev_groups.get('D GRUBU', 0)),
                'development_group_aplus': self._extract_number(dev_groups.get('A PLUS', 0))
            })

        # Development Indicators
        development = self._parse_table_by_header(soup, 'Gelişmişlik Göstergeleri')
        if development:
            location_data.update({
                'monthly_income': self._extract_number(development.get('Kişi Başı Harcanabilir Gelir -Ay - TL', 0)),
                'monthly_savings': self._extract_number(development.get('Tasarruf -Ay - TL', 0)),
                'bank_branch_count': self._extract_number(development.get('Banka Şubesi Sayısı', 0)),
                'atm_count': self._extract_number(development.get('ATM Sayısı', 0)),
                'pharmacy_count': self._extract_number(development.get('Eczane Sayısı', 0)),
                'land_value': self._extract_number(development.get('Arsa Emsal Değeri - TL', 0)),
                'country_group': development.get('Ülke Gelişmişlik Grubu'),
                'province_group': development.get('İl Gelişmişlik Grubu')
            })

        # Expense Ratios
        expenses = self._parse_chart_data(soup, "Harcama Oranları")
        if expenses:
            location_data.update({
                'expense_food': self._extract_number(expenses.get('Gıda', 0)),
                'expense_alcohol_tobacco': self._extract_number(expenses.get('Alkol & Tütün', 0)),
                'expense_clothing': self._extract_number(expenses.get('Giyim', 0)),
                'expense_housing': self._extract_number(expenses.get('Barınma', 0)),
                'expense_furniture': self._extract_number(expenses.get('Mobilya & Ev Eşyası', 0)),
                'expense_communication': self._extract_number(expenses.get('İletişim', 0)),
                'expense_health': self._extract_number(expenses.get('Sağlık', 0)),
                'expense_transportation': self._extract_number(expenses.get('Ulaşım', 0)),
                'expense_entertainment': self._extract_number(expenses.get('Eğlence & Kültür', 0)),
                'expense_education': self._extract_number(expenses.get('Eğitim', 0)),
                'expense_restaurant_hotel': self._extract_number(expenses.get('Restoran & Otel', 0)),
                'expense_other': self._extract_number(expenses.get('Diğer', 0))
            })

        return location_data

    def _parse_table_by_header(self, soup, header_text):
        """Parse table data by card header"""
        result = {}
        for card in soup.find_all('div', class_='card'):
            header = card.find('div', class_='card-header')
            if header and header_text in header.text:
                table = card.find('table', class_='table')
                if table:
                    for row in table.find_all('tr'):
                        cols = row.find_all(['th', 'td'])
                        if len(cols) == 2:
                            key = cols[0].text.strip()
                            value = cols[1].text.strip()
                            result[key] = value
        return result

    def _parse_chart_data(self, soup, header_text):
        """Parse chart data by card header"""
        result = {}
        for card in soup.find_all('div', class_='card'):
            header = card.find('div', class_='card-header')
            if header and header_text in header.text:
                table = card.find('table', class_='table')
                if table:
                    for row in table.find_all('tr'):
                        cols = row.find_all(['td'])
                        if len(cols) == 2:
                            key = cols[0].text.strip()
                            value = cols[1].text.strip()
                            result[key] = value
        return result

    def _extract_number(self, value):
        """Extract and convert numeric values"""
        if not value:
            return None
        try:
            value = str(value).replace('.', '').replace(',', '.')
            value = re.sub(r'[^0-9.-]', '', value)
            if '.' in value:
                return float(value)
            return int(value)
        except (ValueError, TypeError):
            return None

    async def save_to_database(self, location_data):
        """Save the location data to PostgreSQL database"""
        try:
            async with await psycopg.AsyncConnection.connect(**self.db_config) as aconn:
                async with aconn.cursor() as acur:
                    # First try to find if the record exists
                    select_query = """
                        SELECT id FROM neighborhoods 
                        WHERE name = %(name)s 
                        AND province = %(province)s 
                        AND district = %(district)s
                    """
                    await acur.execute(select_query, {
                        'name': location_data.get('name'),
                        'province': location_data.get('province'),
                        'district': location_data.get('district')
                    })
                    existing_record = await acur.fetchone()

                    # Handle geometry separately
                    geom_sql = None
                    if location_data.get('geom'):
                        geom_sql = 'ST_GeomFromText(%(geom)s, 4326)'
                    
                    if existing_record:
                        # Update existing record
                        update_parts = [f"{col} = %({col})s" for col in location_data.keys() 
                                      if col not in ['name', 'province', 'district', 'geom']]
                        if geom_sql:
                            update_parts.append(f"geom = {geom_sql}")
                            
                        update_query = f"""
                            UPDATE neighborhoods SET 
                            {', '.join(update_parts)},
                            updated_at = CURRENT_TIMESTAMP
                            WHERE name = %(name)s 
                            AND province = %(province)s 
                            AND district = %(district)s
                        """
                        await acur.execute(update_query, location_data)
                        print(f"Updated: {location_data.get('name')}")
                    else:
                        # Insert new record
                        columns = list(location_data.keys())
                        values = [f'%({col})s' if col != 'geom' else geom_sql 
                                for col in columns]
                        
                        insert_query = f"""
                            INSERT INTO neighborhoods ({', '.join(columns)})
                            VALUES ({', '.join(v for v in values if v is not None)})
                        """
                        await acur.execute(insert_query, location_data)
                        print(f"Inserted: {location_data.get('name')}")
                    
                    await aconn.commit()
                    
        except Exception as e:
            print(f"Database error: {str(e)}")
            print("Query params:", location_data)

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

    async def crawl(self, start_url):
        """
        Crawl through all districts and neighborhoods from the start URL.
        
        Args:
            start_url (str): The URL to start crawling from (e.g., city page)
        """
        async with aiohttp.ClientSession() as session:
            html = await self.fetch_page(session, start_url)
            if not html:
                print(f"Failed to fetch start URL: {start_url}")
                return
                
            district_links = self.extract_links(html, self.base_url)
            print(f"Found {len(district_links)} districts")
            
            for district_url, district_name in district_links:
                print(f"\nProcessing district: {district_name}")
                
                district_html = await self.fetch_page(session, district_url)
                if not district_html:
                    continue
                    
                neighborhood_links = self.extract_links(district_html, self.base_url)
                print(f"  Found {len(neighborhood_links)} neighborhoods")
                
                for neighborhood_url, neighborhood_name in neighborhood_links:
                    print(f"  Processing neighborhood: {neighborhood_name}")
                    
                    neighborhood_html = await self.fetch_page(session, neighborhood_url)
                    if not neighborhood_html:
                        continue
                        
                    neighborhood_soup = BeautifulSoup(neighborhood_html, 'html.parser')
                    location_data = self.parse_location_details(neighborhood_soup)
                    
                    await self.save_to_database(location_data)
                    
                # Rate limiting between districts
                await asyncio.sleep(self.request_delay)

async def main():
    """Main function to run the scraper"""
    # Get city to scrape from env or default to bursa
    start_city = os.getenv('START_CITY', 'bursa').lower()
    base_url = os.getenv('BASE_URL', 'https://www.mahalleportal.com')
    
    # Initialize scraper
    scraper = NeighborhoodScraper()
    
    # Start crawling
    start_url = f"{base_url}/{start_city}"
    print(f"Starting scraper for: {start_url}")
    print(f"Database: {scraper.db_config['dbname']}@{scraper.db_config['host']}")
    
    await scraper.crawl(start_url)
    
    print("\n✅ Scraping completed!")

if __name__ == "__main__":
    asyncio.run(main())