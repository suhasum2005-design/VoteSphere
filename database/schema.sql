-- VoteSphere Database Schema

CREATE TABLE IF NOT EXISTS aadhaar_verification (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    aadhaar_number TEXT NOT NULL,
    voter_id TEXT NOT NULL,
    mobile TEXT NOT NULL,
    otp TEXT,
    verified_status INTEGER DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    aadhaar TEXT UNIQUE NOT NULL,
    voter_id TEXT UNIQUE NOT NULL,
    role TEXT DEFAULT 'user',
    has_voted INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    party TEXT NOT NULL,
    symbol TEXT DEFAULT '🗳️',
    description TEXT,
    vote_count INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS votes (
    vote_id INTEGER PRIMARY KEY AUTOINCREMENT,
    voter_id TEXT NOT NULL,
    candidate_id INTEGER NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    block_hash TEXT,
    voter_hash TEXT,
    FOREIGN KEY (candidate_id) REFERENCES candidates(id)
);

CREATE TABLE IF NOT EXISTS blockchain_blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    block_index INTEGER NOT NULL,
    voter_hash TEXT NOT NULL,
    vote TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    block_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fraud_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    voter_id TEXT,
    ip_address TEXT,
    action TEXT,
    fraud_score REAL,
    status TEXT DEFAULT 'normal',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT,
    ip_address TEXT,
    success INTEGER DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Insert default admin user (password: admin123)
INSERT OR IGNORE INTO users (name, email, password, aadhaar, voter_id, role)
VALUES ('Admin User', 'admin@votesphere.gov', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewsSyS7eC.X5tSVW', '000000000000', 'ADMIN0001', 'admin');

-- Insert sample candidates
INSERT OR IGNORE INTO candidates (name, party, symbol, description) VALUES
('Rajesh Kumar', 'National Democratic Party', 'NDP', 'Committed to development and progress'),
('Priya Sharma', 'United Progressive Alliance', 'UPA', 'Champion of social justice and equality'),
('Arun Patel', 'Peoples Justice Front', 'PJF', 'Voice of the farmers and rural communities'),
('Meera Singh', 'Green India Party', 'GIP', 'Environmental sustainability and clean energy');
