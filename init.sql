-- Create database tables for Kesiwa scam prevention system

CREATE TABLE IF NOT EXISTS scammers (
    id SERIAL PRIMARY KEY,
    identifier VARCHAR(100) NOT NULL,
    identifier_type VARCHAR(20) NOT NULL,
    scam_type VARCHAR(50),
    confidence_score FLOAT DEFAULT 0.0,
    report_count INT DEFAULT 1,
    risk_level VARCHAR(20),
    first_reported TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_reported TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'active',
    notes TEXT,
    UNIQUE(identifier, identifier_type)
);

CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
    reporter_id VARCHAR(100),
    identifier VARCHAR(100) NOT NULL,
    identifier_type VARCHAR(20) NOT NULL,
    scam_type VARCHAR(50),
    description TEXT,
    evidence_message TEXT,
    evidence_url TEXT,
    risk_level VARCHAR(20),
    confidence_score FLOAT DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transactions (
    id SERIAL PRIMARY KEY,
    sender_number VARCHAR(20),
    receiver_number VARCHAR(20),
    amount DECIMAL(10, 2),
    timestamp TIMESTAMP,
    is_fraud BOOLEAN,
    device_id VARCHAR(100),
    location VARCHAR(100)
);

CREATE INDEX IF NOT EXISTS idx_scammers_identifier ON scammers(identifier);
CREATE INDEX IF NOT EXISTS idx_scammers_identifier_type ON scammers(identifier, identifier_type);
CREATE INDEX IF NOT EXISTS idx_scammers_status ON scammers(status);
CREATE INDEX IF NOT EXISTS idx_scammers_risk ON scammers(risk_level);
CREATE INDEX IF NOT EXISTS idx_reports_identifier ON reports(identifier);
CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at DESC);
