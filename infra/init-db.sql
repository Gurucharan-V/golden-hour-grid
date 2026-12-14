-- Golden Hour Grid Database Schema
-- PostgreSQL with PostGIS extensions

CREATE EXTENSION IF NOT EXISTS postgis;
-- pgrouting is not included in postgis/postgis:16-3.4 and is not required by the schema
-- CREATE EXTENSION IF NOT EXISTS pgrouting;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Corridors (e.g., NH-32 Chennai to Trichy)
CREATE TABLE corridors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    highway_tag VARCHAR(50), -- e.g., 'NH 32'
    geometry GEOMETRY(LINESTRING, 4326) NOT NULL,
    length_km NUMERIC(10, 2),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Grid cells (1km segments along corridor)
CREATE TABLE grid_cells (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    sequence_num INTEGER NOT NULL, -- order along corridor
    geometry GEOMETRY(POLYGON, 4326) NOT NULL,
    center_point GEOMETRY(POINT, 4326) NOT NULL,
    km_start NUMERIC(10, 2) NOT NULL,
    km_end NUMERIC(10, 2) NOT NULL,
    drive_time_30min BOOLEAN DEFAULT FALSE,
    drive_time_60min BOOLEAN DEFAULT FALSE,
    traffic_exposure_aadt INTEGER, -- Annual Average Daily Traffic
    crash_density_score NUMERIC(10, 4), -- simulated/aggregated
    mobile_coverage_quality VARCHAR(20), -- 'good', 'poor', 'dead_zone'
    priority_score NUMERIC(10, 4), -- weighted score for trauma desert ranking
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_grid_cells_corridor ON grid_cells(corridor_id);
CREATE INDEX idx_grid_cells_geom ON grid_cells USING GIST(geometry);
CREATE INDEX idx_grid_cells_priority ON grid_cells(priority_score DESC);

-- Hospitals
CREATE TABLE hospitals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    address TEXT,
    geometry GEOMETRY(POINT, 4326) NOT NULL,
    phone VARCHAR(50),
    trauma_level VARCHAR(50), -- 'Level 1', 'Level 2', 'Level 3', 'Non-trauma'
    trauma_capable BOOLEAN DEFAULT FALSE,
    beds_total INTEGER,
    icu_beds INTEGER,
    operating_theatres INTEGER,
    blood_bank BOOLEAN DEFAULT FALSE,
    ct_scan BOOLEAN DEFAULT FALSE,
    mri BOOLEAN DEFAULT FALSE,
    orthopedic_surgeon_24x7 BOOLEAN DEFAULT FALSE,
    neurosurgeon_24x7 BOOLEAN DEFAULT FALSE,
    anesthesiologist_24x7 BOOLEAN DEFAULT FALSE,
    pmjay_empanelled BOOLEAN DEFAULT FALSE,
    source VARCHAR(100), -- 'data.gov.in', 'PM-JAY', 'MoHFW', 'simulated'
    is_simulated BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_hospitals_geom ON hospitals USING GIST(geometry);
CREATE INDEX idx_hospitals_trauma ON hospitals(trauma_capable);

-- First Aid Nodes (dhabas, fuel pumps, toll plazas)
CREATE TABLE first_aid_nodes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    node_type VARCHAR(50), -- 'dhaba', 'fuel_pump', 'toll_plaza', 'police_post', 'patrol_base'
    geometry GEOMETRY(POINT, 4326) NOT NULL,
    address TEXT,
    phone VARCHAR(50),
    has_first_aid_kit BOOLEAN DEFAULT FALSE,
    has_trained_staff BOOLEAN DEFAULT FALSE,
    operating_hours VARCHAR(100), -- e.g., '24x7', '06:00-22:00'
    contact_person VARCHAR(255),
    source VARCHAR(100), -- 'OSM', 'NHAI', 'simulated'
    is_simulated BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_first_aid_nodes_geom ON first_aid_nodes USING GIST(geometry);
CREATE INDEX idx_first_aid_nodes_type ON first_aid_nodes(node_type);

-- Ambulance Bases (108, NHAI toll plaza, patrol vehicles)
CREATE TABLE ambulance_bases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    base_type VARCHAR(50), -- '108', 'NHAI_toll', 'patrol', 'private', 'simulated'
    geometry GEOMETRY(POINT, 4326) NOT NULL,
    address TEXT,
    phone VARCHAR(50),
    ambulances_count INTEGER DEFAULT 1,
    als_count INTEGER DEFAULT 0, -- Advanced Life Support
    bls_count INTEGER DEFAULT 1, -- Basic Life Support
    operating_hours VARCHAR(100) DEFAULT '24x7',
    coverage_radius_km NUMERIC(6, 2),
    source VARCHAR(100),
    is_simulated BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ambulance_bases_geom ON ambulance_bases USING GIST(geometry);

-- Drive Time Matrix (cached from OSRM)
-- corridor_id, from_type, from_id, to_type, to_id, hour_of_day, weather_condition, drive_time_minutes
CREATE TABLE drive_time_matrix (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    from_type VARCHAR(50) NOT NULL, -- 'grid_cell', 'hospital', 'first_aid_node', 'ambulance_base'
    from_id UUID NOT NULL,
    to_type VARCHAR(50) NOT NULL,
    to_id UUID NOT NULL,
    hour_of_day SMALLINT NOT NULL CHECK (hour_of_day >= 0 AND hour_of_day <= 23),
    weather_condition VARCHAR(20) DEFAULT 'clear', -- 'clear', 'monsoon', 'fog', 'festival'
    drive_time_minutes NUMERIC(6, 2) NOT NULL,
    distance_km NUMERIC(6, 2),
    route_geometry GEOMETRY(LINESTRING, 4326),
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(corridor_id, from_type, from_id, to_type, to_id, hour_of_day, weather_condition)
);

CREATE INDEX idx_drive_time_from ON drive_time_matrix(corridor_id, from_type, from_id, hour_of_day, weather_condition);
CREATE INDEX idx_drive_time_to ON drive_time_matrix(corridor_id, to_type, to_id, hour_of_day, weather_condition);

-- Placement Optimisation Runs
CREATE TABLE placement_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    algorithm VARCHAR(50), -- 'p-median', 'max-coverage', 'greedy'
    params JSONB, -- {ambulances_to_add: N, first_aid_nodes_to_add: M, hour_of_day: 14, weather: 'clear'}
    existing_ambulance_base_ids UUID[],
    existing_first_aid_node_ids UUID[],
    proposed_ambulance_base_ids UUID[],
    proposed_first_aid_node_ids UUID[],
    coverage_before_pct NUMERIC(5, 2),
    coverage_after_pct NUMERIC(5, 2),
    km_covered_before NUMERIC(8, 2),
    km_covered_after NUMERIC(8, 2),
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'running', 'completed', 'failed'
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- Monte Carlo Simulation Runs
CREATE TABLE simulation_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    placement_run_id UUID REFERENCES placement_runs(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    num_iterations INTEGER NOT NULL,
    crash_rate_per_km_per_year NUMERIC(10, 4),
    fatality_rate_without_trauma_care NUMERIC(5, 4),
    fatality_rate_with_trauma_care NUMERIC(5, 4),
    response_time_threshold_minutes INTEGER DEFAULT 60,
    assumptions JSONB,
    results JSONB, -- {lives_saved_mean, lives_saved_ci_lower, lives_saved_ci_upper, ...}
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- Scan Logs (from all channels: QR, WhatsApp, SMS, missed call)
CREATE TABLE scan_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    channel VARCHAR(20) NOT NULL, -- 'qr', 'whatsapp', 'sms', 'missed_call', 'offline_queue'
    scan_timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    location GEOMETRY(POINT, 4326),
    location_accuracy_meters INTEGER,
    location_source VARCHAR(50), -- 'gps', 'cell_tower', 'landmark_km', 'manual'
    language VARCHAR(10) DEFAULT 'en', -- 'en', 'ta', 'hi'
    recommended_hospital_id UUID REFERENCES hospitals(id),
    recommended_first_aid_node_id UUID REFERENCES first_aid_nodes(id),
    estimated_ambulance_arrival_minutes NUMERIC(6, 2),
    estimated_hospital_arrival_minutes NUMERIC(6, 2),
    actual_ambulance_arrival_minutes NUMERIC(6, 2),
    actual_hospital_arrival_minutes NUMERIC(6, 2),
    caller_phone_hash VARCHAR(64), -- SHA-256 for rate limiting
    emergency_card_accessed BOOLEAN DEFAULT FALSE,
    synced_at TIMESTAMPTZ, -- for offline queue
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_scan_logs_corridor_time ON scan_logs(corridor_id, scan_timestamp DESC);
CREATE INDEX idx_scan_logs_channel ON scan_logs(channel);
CREATE INDEX idx_scan_logs_location ON scan_logs USING GIST(location);

-- Calibration Data (actual vs estimated)
CREATE TABLE calibration_points (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    grid_cell_id UUID REFERENCES grid_cells(id) ON DELETE SET NULL,
    from_type VARCHAR(50) NOT NULL,
    from_id UUID NOT NULL,
    to_type VARCHAR(50) NOT NULL,
    to_id UUID NOT NULL,
    hour_of_day SMALLINT NOT NULL,
    weather_condition VARCHAR(20) DEFAULT 'clear',
    estimated_minutes NUMERIC(6, 2) NOT NULL,
    actual_minutes NUMERIC(6, 2) NOT NULL,
    sample_count INTEGER DEFAULT 1,
    source VARCHAR(50), -- 'scan_log', 'manual', 'nhai'
    recorded_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_calibration_lookup ON calibration_points(corridor_id, from_type, from_id, to_type, to_id, hour_of_day, weather_condition);

-- District Report Cards
CREATE TABLE district_report_cards (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    corridor_id UUID REFERENCES corridors(id) ON DELETE CASCADE,
    district_name VARCHAR(255) NOT NULL,
    state VARCHAR(100) DEFAULT 'Tamil Nadu',
    total_corridor_km NUMERIC(8, 2),
    trauma_desert_km NUMERIC(8, 2), -- km with >60 min to trauma hospital
    trauma_desert_pct NUMERIC(5, 2),
    population_exposed INTEGER,
    crash_density_weighted NUMERIC(10, 4),
    coverage_60min_pct NUMERIC(5, 2),
    grade VARCHAR(2), -- 'A', 'B', 'C', 'D', 'F'
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(corridor_id, district_name)
);

-- Emergency Cards (encrypted, user-controlled)
CREATE TABLE emergency_cards (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    card_token VARCHAR(64) UNIQUE NOT NULL, -- random token in QR URL
    encrypted_data BYTEA NOT NULL, -- AES-256-GCM encrypted JSON
    encryption_key_hash VARCHAR(64) NOT NULL, -- SHA-256 of user's key
    access_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_emergency_cards_token ON emergency_cards(card_token);

-- Insert pilot corridor: NH-32 Chennai to Trichy (~330 km)
INSERT INTO corridors (id, name, description, highway_tag, geometry, length_km)
VALUES (
    'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11',
    'NH-32 Chennai to Tiruchirappalli',
    'Pilot corridor for Golden Hour Grid - Chennai to Trichy via NH-32',
    'NH 32',
    ST_GeomFromText('LINESTRING(80.2707 13.0827, 80.2280 13.0067, 79.9865 12.7907, 79.8307 12.5250, 79.1325 11.9347, 78.7047 11.0168, 78.6969 10.7905)', 4326),
    330.0
)
ON CONFLICT (id) DO NOTHING;

-- Sample hospitals (simulated - labeled as such)
INSERT INTO hospitals (id, name, address, geometry, phone, trauma_level, trauma_capable, beds_total, icu_beds, operating_theatres, blood_bank, ct_scan, mri, orthopedic_surgeon_24x7, neurosurgeon_24x7, anesthesiologist_24x7, pmjay_empanelled, source, is_simulated)
VALUES
    ('11111111-1111-1111-1111-000000000001', 'Government Rajaji Hospital', 'Madurai, Tamil Nadu', ST_SetSRID(ST_MakePoint(78.1198, 9.9252), 4326), '0452-2532532', 'Level 1', TRUE, 2500, 120, 25, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, 'MoHFW', FALSE),
    ('11111111-1111-1111-1111-000000000002', 'Apollo Hospital Chennai', 'Greams Road, Chennai, Tamil Nadu', ST_SetSRID(ST_MakePoint(80.2707, 13.0604), 4326), '044-28290200', 'Level 1', TRUE, 600, 80, 18, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, 'PM-JAY', FALSE),
    ('11111111-1111-1111-1111-000000000003', 'Government Hospital Chengalpattu', 'Chengalpattu, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.9865, 12.6945), 4326), '044-27422222', 'Level 2', TRUE, 500, 20, 8, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'MoHFW', FALSE),
    ('11111111-1111-1111-1111-000000000004', 'Government Hospital Villupuram', 'Villupuram, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.4929, 11.9416), 4326), '04146-222222', 'Level 2', TRUE, 400, 15, 6, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'MoHFW', FALSE),
    ('11111111-1111-1111-1111-000000000005', 'Government Hospital Cuddalore', 'Cuddalore, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.7587, 11.7482), 4326), '04142-222222', 'Level 2', TRUE, 350, 12, 5, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'MoHFW', FALSE),
    ('11111111-1111-1111-1111-000000000006', 'Government Hospital Thanjavur', 'Thanjavur, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.1378, 10.7870), 4326), '04362-222222', 'Level 2', TRUE, 500, 20, 8, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'MoHFW', FALSE),
    ('11111111-1111-1111-1111-000000000007', 'Government Hospital Trichy', 'Trichy, Tamil Nadu', ST_SetSRID(ST_MakePoint(78.7047, 10.7905), 4326), '0431-2422222', 'Level 2', TRUE, 600, 25, 10, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, 'MoHFW', FALSE),
    ('11111111-1111-1111-1111-000000000008', 'Simulated Trauma Center - Kanchipuram', 'Kanchipuram, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.7037, 12.8342), 4326), '044-27222222', 'Level 2', TRUE, 300, 10, 4, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'Simulated', TRUE),
    ('11111111-1111-1111-1111-000000000009', 'Simulated Trauma Center - Tindivanam', 'Tindivanam, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.6500, 12.2300), 4326), '04147-222222', 'Level 2', TRUE, 250, 8, 3, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'Simulated', TRUE),
    ('11111111-1111-1111-1111-000000000010', 'Simulated Trauma Center - Ulundurpet', 'Ulundurpet, Tamil Nadu', ST_SetSRID(ST_MakePoint(79.2800, 11.7200), 4326), '04149-222222', 'Level 2', TRUE, 200, 6, 3, TRUE, TRUE, FALSE, TRUE, FALSE, TRUE, TRUE, 'Simulated', TRUE)
ON CONFLICT (id) DO NOTHING;

-- Sample first aid nodes (simulated - labeled as such)
INSERT INTO first_aid_nodes (id, name, node_type, geometry, address, phone, has_first_aid_kit, has_trained_staff, operating_hours, contact_person, source, is_simulated, is_active)
VALUES
    ('22222222-2222-2222-2222-000000000001', 'NHAI Toll Plaza - Sriperumbudur', 'toll_plaza', ST_SetSRID(ST_MakePoint(79.9432, 12.9667), 4326), 'Sriperumbudur, NH-32', '044-27123456', TRUE, TRUE, '24x7', 'Toll Manager', 'NHAI', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000002', 'Indian Oil - Chengalpattu', 'fuel_pump', ST_SetSRID(ST_MakePoint(79.9865, 12.7907), 4326), 'NH-32, Chengalpattu', '044-27423456', TRUE, TRUE, '24x7', 'Station Manager', 'OSM', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000003', 'Hotel Saravana Bhavan - Tindivanam', 'dhaba', ST_SetSRID(ST_MakePoint(79.6500, 12.2300), 4326), 'NH-32, Tindivanam', '04147-223456', TRUE, TRUE, '06:00-23:00', 'Manager', 'OSM', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000004', 'HP Petrol Pump - Villupuram', 'fuel_pump', ST_SetSRID(ST_MakePoint(79.4929, 11.9416), 4326), 'NH-32, Villupuram', '04146-223456', TRUE, TRUE, '24x7', 'Station Manager', 'OSM', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000005', 'Ananda Bhavan - Ulundurpet', 'dhaba', ST_SetSRID(ST_MakePoint(79.2800, 11.7200), 4326), 'NH-32, Ulundurpet', '04149-223456', TRUE, TRUE, '06:00-22:00', 'Manager', 'OSM', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000006', 'Bharat Petroleum - Cuddalore', 'fuel_pump', ST_SetSRID(ST_MakePoint(79.7587, 11.7482), 4326), 'NH-32, Cuddalore', '04142-223456', TRUE, TRUE, '24x7', 'Station Manager', 'OSM', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000007', 'NHAI Toll Plaza - Panruti', 'toll_plaza', ST_SetSRID(ST_MakePoint(79.5500, 11.7700), 4326), 'Panruti, NH-32', '04142-223457', TRUE, TRUE, '24x7', 'Toll Manager', 'NHAI', FALSE, TRUE),
    ('22222222-2222-2222-2222-000000000008', 'Simulated First Aid Node - KM 180', 'dhaba', ST_SetSRID(ST_MakePoint(79.0000, 11.5000), 4326), 'NH-32, KM 180', '04362-223456', TRUE, TRUE, '06:00-22:00', 'Simulated Contact', 'Simulated', TRUE, TRUE),
    ('22222222-2222-2222-2222-000000000009', 'Simulated First Aid Node - KM 220', 'fuel_pump', ST_SetSRID(ST_MakePoint(78.8500, 11.2000), 4326), 'NH-32, KM 220', '04362-223457', TRUE, TRUE, '24x7', 'Simulated Contact', 'Simulated', TRUE, TRUE),
    ('22222222-2222-2222-2222-000000000010', 'Simulated First Aid Node - KM 280', 'dhaba', ST_SetSRID(ST_MakePoint(78.7500, 10.9000), 4326), 'NH-32, KM 280', '04362-223458', TRUE, TRUE, '06:00-22:00', 'Simulated Contact', 'Simulated', TRUE, TRUE)
ON CONFLICT (id) DO NOTHING;

-- Sample ambulance bases (simulated - labeled as such)
INSERT INTO ambulance_bases (id, name, base_type, geometry, address, phone, ambulances_count, als_count, bls_count, operating_hours, coverage_radius_km, source, is_simulated, is_active)
VALUES
    ('33333333-3333-3333-3333-000000000001', '108 Base - Chennai', '108', ST_SetSRID(ST_MakePoint(80.2707, 13.0827), 4326), 'Chennai, Tamil Nadu', '108', 5, 2, 3, '24x7', 30.0, 'GVK EMRI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000002', '108 Base - Chengalpattu', '108', ST_SetSRID(ST_MakePoint(79.9865, 12.6945), 4326), 'Chengalpattu, Tamil Nadu', '108', 3, 1, 2, '24x7', 25.0, 'GVK EMRI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000003', '108 Base - Villupuram', '108', ST_SetSRID(ST_MakePoint(79.4929, 11.9416), 4326), 'Villupuram, Tamil Nadu', '108', 2, 1, 1, '24x7', 20.0, 'GVK EMRI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000004', '108 Base - Cuddalore', '108', ST_SetSRID(ST_MakePoint(79.7587, 11.7482), 4326), 'Cuddalore, Tamil Nadu', '108', 2, 1, 1, '24x7', 20.0, 'GVK EMRI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000005', '108 Base - Trichy', '108', ST_SetSRID(ST_MakePoint(78.7047, 10.7905), 4326), 'Trichy, Tamil Nadu', '108', 4, 2, 2, '24x7', 30.0, 'GVK EMRI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000006', 'NHAI Toll Plaza Ambulance - Sriperumbudur', 'NHAI_toll', ST_SetSRID(ST_MakePoint(79.9432, 12.9667), 4326), 'Sriperumbudur Toll Plaza', '044-27123456', 1, 0, 1, '24x7', 15.0, 'NHAI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000007', 'NHAI Toll Plaza Ambulance - Panruti', 'NHAI_toll', ST_SetSRID(ST_MakePoint(79.5500, 11.7700), 4326), 'Panruti Toll Plaza', '04142-223457', 1, 0, 1, '24x7', 15.0, 'NHAI', FALSE, TRUE),
    ('33333333-3333-3333-3333-000000000008', 'Simulated 108 Base - Tindivanam', '108', ST_SetSRID(ST_MakePoint(79.6500, 12.2300), 4326), 'Tindivanam, Tamil Nadu', '108', 2, 1, 1, '24x7', 20.0, 'Simulated', TRUE, TRUE),
    ('33333333-3333-3333-3333-000000000009', 'Simulated 108 Base - Ulundurpet', '108', ST_SetSRID(ST_MakePoint(79.2800, 11.7200), 4326), 'Ulundurpet, Tamil Nadu', '108', 1, 0, 1, '24x7', 15.0, 'Simulated', TRUE, TRUE),
    ('33333333-3333-3333-3333-000000000010', 'Highway Patrol Base - Villupuram', 'patrol', ST_SetSRID(ST_MakePoint(79.4929, 11.9416), 4326), 'Villupuram, Tamil Nadu', '04146-224455', 2, 0, 2, '24x7', 25.0, 'NHAI', FALSE, TRUE)
ON CONFLICT (id) DO NOTHING;