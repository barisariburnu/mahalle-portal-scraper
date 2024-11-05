-- Enable PostGIS extension if not already enabled
CREATE EXTENSION IF NOT EXISTS postgis;

-- Drop table if exists
DROP TABLE IF EXISTS neighborhoods;

-- Create neighborhoods table
CREATE TABLE neighborhoods (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    province VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    postal_code VARCHAR(5),
    geom GEOMETRY(GEOMETRY, 4326),
    
    -- Basic Information
    street_count INTEGER,
    population_density NUMERIC,
    business_license_count INTEGER,
    residential_unit_count INTEGER,
    total_population INTEGER,
    male_population INTEGER,
    female_population INTEGER,
    
    -- Area Usage (in square meters)
    area_mining_construction NUMERIC,
    area_nature NUMERIC,
    area_sports NUMERIC,
    area_water NUMERIC,
    area_agriculture NUMERIC,
    area_transportation NUMERIC,
    area_residential NUMERIC,
    area_commercial NUMERIC,
    area_green NUMERIC,
    
    -- Physical Condition and Risks
    earthquake_pga475 NUMERIC,
    ground_disorder_degree NUMERIC,
    ground_disorder_ratio NUMERIC,
    gas_station_count INTEGER,
    airport_distance NUMERIC,
    fault_line_distance NUMERIC,
    min_elevation NUMERIC,
    max_elevation NUMERIC,
    avg_elevation NUMERIC,
    
    -- Climate Information
    avg_temperature NUMERIC,
    min_temperature NUMERIC,
    rain_precipitation NUMERIC,
    snow_precipitation NUMERIC,
    
    -- Population Demographics (Marital Status)
    marital_divorced INTEGER,
    marital_widowed INTEGER,
    marital_married INTEGER,
    marital_single INTEGER,
    
    -- Education Status
    education_other INTEGER,
    education_primary INTEGER,
    education_middle INTEGER,
    education_high INTEGER,
    education_bachelor INTEGER,
    education_master INTEGER,
    education_phd INTEGER,
    
    -- Registration Information
    registered_cities JSONB,
    
    -- Development Groups
    development_group_a INTEGER,
    development_group_b INTEGER,
    development_group_c INTEGER,
    development_group_d INTEGER,
    development_group_aplus INTEGER,
    
    -- Development Indicators
    monthly_income NUMERIC,
    monthly_savings NUMERIC,
    bank_branch_count INTEGER,
    atm_count INTEGER,
    pharmacy_count INTEGER,
    land_value NUMERIC,
    country_group VARCHAR(50),
    province_group VARCHAR(50),
    
    -- Expense Ratios (percentages)
    expense_food NUMERIC,
    expense_alcohol_tobacco NUMERIC,
    expense_clothing NUMERIC,
    expense_housing NUMERIC,
    expense_furniture NUMERIC,
    expense_communication NUMERIC,
    expense_health NUMERIC,
    expense_transportation NUMERIC,
    expense_entertainment NUMERIC,
    expense_education NUMERIC,
    expense_restaurant_hotel NUMERIC,
    expense_other NUMERIC,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_neighborhoods_name ON neighborhoods(name);
CREATE INDEX idx_neighborhoods_province ON neighborhoods(province);
CREATE INDEX idx_neighborhoods_district ON neighborhoods(district);
CREATE INDEX idx_neighborhoods_geom ON neighborhoods USING GIST(geom);

-- Create unique constraint for neighborhood-province-district combination
CREATE UNIQUE INDEX idx_unique_neighborhood 
ON neighborhoods(name, province, district);

-- Add comment to the table
COMMENT ON TABLE neighborhoods IS 'Stores detailed information about neighborhoods including demographics, geography, and various statistics';