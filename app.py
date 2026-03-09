# -*- coding: utf-8 -*-
"""
VoteSphere - AI & Blockchain Based Secure Voting System
Main Flask Application
"""

import os
import sys

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from datetime import datetime
import json

from backend.database import (
    init_db, execute_query, get_voter_count, get_votes_cast,
    get_candidate_results, get_fraud_alerts, get_all_users, get_db_path
)
from backend.auth import (
    hash_password, check_password, generate_otp, store_otp,
    verify_otp, hash_voter_identity, validate_aadhaar, validate_voter_id,
    log_login_attempt
)
from backend.blockchain import VoteSphereBlockchain, get_blockchain
from backend.ai_model import get_fraud_detector

import sqlite3

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')
app.secret_key = 'votesphere-secret-key-2024-secure'

# Initialize DB on startup
init_db()

# Initialize blockchain and load saved blocks from DB
blockchain = get_blockchain()
fraud_detector = get_fraud_detector()


def load_blockchain_from_db():
    """Restore blockchain from database on startup"""
    blocks = execute_query(
        "SELECT * FROM blockchain_blocks ORDER BY block_index ASC",
        fetchall=True
    )
    # Skip genesis — already created; add remaining
    for b in blocks:
        if b['block_index'] > 0:
            from backend.blockchain import Block
            blk = Block(b['block_index'], b['voter_hash'], b['vote'],
                        b['previous_hash'], b['timestamp'])
            blk.hash = b['block_hash']
            blockchain.chain.append(blk)


try:
    load_blockchain_from_db()
except Exception as e:
    print(f"[WARN] Could not restore blockchain from DB: {e}")


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────── HOME ────────────────────────────────────────────

@app.route('/')
def index():
    total_voters = get_voter_count()
    votes_cast = get_votes_cast()
    candidates = get_candidate_results()
    return render_template('index.html',
                           total_voters=total_voters,
                           votes_cast=votes_cast,
                           candidates=candidates)


# ─────────────────────── IDENTITY VERIFICATION ───────────────────────────────

@app.route('/verify', methods=['GET', 'POST'])
def verify():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'send_otp':
            aadhaar = request.form.get('aadhaar', '').strip()
            voter_id = request.form.get('voter_id', '').strip()
            mobile = request.form.get('mobile', '').strip()

            if not validate_aadhaar(aadhaar):
                return jsonify({'success': False, 'message': 'Invalid Aadhaar number (must be 12 digits)'})
            if not validate_voter_id(voter_id):
                return jsonify({'success': False, 'message': 'Invalid Voter ID format'})
            if len(mobile) != 10 or not mobile.isdigit():
                return jsonify({'success': False, 'message': 'Invalid mobile number (10 digits required)'})

            # Check if already registered
            existing = execute_query(
                "SELECT id FROM users WHERE aadhaar=? OR voter_id=?",
                (aadhaar, voter_id), fetchone=True
            )
            if existing:
                return jsonify({'success': False, 'message': 'This Aadhaar/Voter ID is already registered'})

            otp = generate_otp()
            store_otp(mobile, otp)

            # Save verification record
            execute_query(
                "INSERT OR REPLACE INTO aadhaar_verification (aadhaar_number, voter_id, mobile, otp) VALUES (?,?,?,?)",
                (aadhaar, voter_id, mobile, otp), commit=True
            )

            # Store in session for next step
            session['verify_aadhaar'] = aadhaar
            session['verify_voter_id'] = voter_id
            session['verify_mobile'] = mobile

            print(f"[OTP] Generated OTP {otp} for mobile {mobile}")  # In prod: send via SMS API
            return jsonify({'success': True, 'message': f'OTP sent to +91-XXXXXX{mobile[-4:]}', 'demo_otp': otp})

        elif action == 'verify_otp':
            mobile = session.get('verify_mobile')
            otp = request.form.get('otp', '').strip()

            if not mobile:
                return jsonify({'success': False, 'message': 'Session expired. Please restart verification.'})

            if verify_otp(mobile, otp):
                execute_query(
                    "UPDATE aadhaar_verification SET verified_status=1 WHERE mobile=?",
                    (mobile,), commit=True
                )
                session['identity_verified'] = True
                return jsonify({'success': True, 'message': 'Identity verified successfully! Redirecting to registration...'})
            else:
                return jsonify({'success': False, 'message': 'Invalid or expired OTP. Please try again.'})

    return render_template('verify.html')


# ─────────────────────────── REGISTRATION ────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if not session.get('identity_verified'):
        flash('Please complete identity verification first.', 'warning')
        return redirect(url_for('verify'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        aadhaar = session.get('verify_aadhaar')
        voter_id = session.get('verify_voter_id')

        if not all([name, email, password]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))

        if len(password) < 8:
            flash('Password must be at least 8 characters.', 'danger')
            return redirect(url_for('register'))

        # Check duplicate
        existing = execute_query(
            "SELECT id FROM users WHERE email=? OR aadhaar=? OR voter_id=?",
            (email, aadhaar, voter_id), fetchone=True
        )
        if existing:
            flash('Email, Aadhaar or Voter ID already registered.', 'danger')
            return redirect(url_for('register'))

        hashed_pw = hash_password(password)
        execute_query(
            "INSERT INTO users (name, email, password, aadhaar, voter_id, role) VALUES (?,?,?,?,?,?)",
            (name, email, hashed_pw, aadhaar, voter_id, 'user'), commit=True
        )

        # Clear verify session
        session.pop('identity_verified', None)
        session.pop('verify_aadhaar', None)
        session.pop('verify_voter_id', None)
        session.pop('verify_mobile', None)

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html',
                           aadhaar=session.get('verify_aadhaar', ''),
                           voter_id=session.get('verify_voter_id', ''))


# ─────────────────────────── LOGIN ───────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard') if session.get('role') == 'user' else url_for('admin'))

    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')
        ip = request.remote_addr

        user = execute_query(
            "SELECT * FROM users WHERE email=? OR voter_id=?",
            (identifier, identifier), fetchone=True
        )

        if not user or not check_password(password, user['password']):
            log_login_attempt(identifier, ip, False)
            flash('Invalid credentials. Please try again.', 'danger')
            return redirect(url_for('login'))

        # AI fraud check on login
        fraud_result = fraud_detector.analyze_login_behavior(identifier, ip, get_db_path())
        if fraud_result['status'] == 'fraud_detected':
            execute_query(
                "INSERT INTO fraud_logs (voter_id, ip_address, action, fraud_score, status) VALUES (?,?,?,?,?)",
                (user['voter_id'], ip, 'login_attempt', fraud_result['fraud_score'], 'fraud_detected'),
                commit=True
            )
            flash('Suspicious activity detected. Your attempt has been logged.', 'danger')
            return redirect(url_for('login'))

        log_login_attempt(identifier, ip, True)

        session['user_id'] = user['id']
        session['name'] = user['name']
        session['email'] = user['email']
        session['voter_id'] = user['voter_id']
        session['aadhaar'] = user['aadhaar']
        session['role'] = user['role']
        session['has_voted'] = bool(user['has_voted'])

        if user['role'] == 'admin':
            return redirect(url_for('admin'))
        return redirect(url_for('dashboard'))

    return render_template('login.html')


# ─────────────────────────── LOGOUT ──────────────────────────────────────────

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))


# ─────────────────────────── VOTER DASHBOARD ─────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') == 'admin':
        return redirect(url_for('admin'))
    candidates = get_candidate_results()
    return render_template('dashboard.html', candidates=candidates)


# ─────────────────────────── VOTING ──────────────────────────────────────────

@app.route('/vote', methods=['GET', 'POST'])
@login_required
def vote():
    if session.get('role') == 'admin':
        return redirect(url_for('admin'))

    if session.get('has_voted'):
        flash('You have already cast your vote.', 'info')
        return redirect(url_for('dashboard'))

    candidates = execute_query("SELECT * FROM candidates", fetchall=True)

    if request.method == 'POST':
        candidate_id = request.form.get('candidate_id')
        voter_id = session.get('voter_id')
        aadhaar = session.get('aadhaar')
        ip = request.remote_addr

        if not candidate_id:
            flash('Please select a candidate.', 'warning')
            return redirect(url_for('vote'))

        # Re-check has_voted in DB to prevent race conditions
        user = execute_query("SELECT has_voted FROM users WHERE id=?", (session['user_id'],), fetchone=True)
        if user and user['has_voted']:
            flash('You have already voted!', 'danger')
            return redirect(url_for('dashboard'))

        # AI fraud check on voting action
        current_hour = datetime.now().hour
        fraud_result = fraud_detector.predict({
            'login_attempts': 0,
            'voting_hour': current_hour,
            'same_ip_votes': 0,
            'vote_frequency': 0,
            'days_since_registration': 30
        })

        log_fraud = fraud_result['status'] == 'fraud_detected'
        if log_fraud:
            execute_query(
                "INSERT INTO fraud_logs (voter_id, ip_address, action, fraud_score, status) VALUES (?,?,?,?,?)",
                (voter_id, ip, 'vote_submission', fraud_result['fraud_score'], 'fraud_detected'),
                commit=True
            )
            flash('Suspicious activity flagged. Vote recorded under review.', 'warning')

        # Generate voter hash (anonymized)
        voter_hash = hash_voter_identity(voter_id, aadhaar)
        candidate = execute_query("SELECT name FROM candidates WHERE id=?", (candidate_id,), fetchone=True)
        vote_data = f"VOTE:{candidate['name']}:{candidate_id}"

        # Add to blockchain
        new_block = blockchain.add_block(voter_hash, vote_data)

        # Save block to DB
        execute_query(
            """INSERT INTO blockchain_blocks
               (block_index, voter_hash, vote, timestamp, previous_hash, block_hash)
               VALUES (?,?,?,?,?,?)""",
            (new_block.block_index, new_block.voter_hash, new_block.vote,
             new_block.timestamp, new_block.previous_hash, new_block.hash),
            commit=True
        )

        # Record vote
        execute_query(
            "INSERT INTO votes (voter_id, candidate_id, block_hash, voter_hash) VALUES (?,?,?,?)",
            (voter_id, candidate_id, new_block.hash, voter_hash), commit=True
        )

        # Update candidate count and mark user as voted
        execute_query("UPDATE candidates SET vote_count=vote_count+1 WHERE id=?", (candidate_id,), commit=True)
        execute_query("UPDATE users SET has_voted=1 WHERE id=?", (session['user_id'],), commit=True)
        session['has_voted'] = True

        flash('Your vote has been cast and recorded on the blockchain!', 'success')
        return redirect(url_for('vote_confirmation', block_hash=new_block.hash))

    return render_template('vote.html', candidates=candidates)


@app.route('/vote/confirmation/<block_hash>')
@login_required
def vote_confirmation(block_hash):
    return render_template('vote_confirmation.html', block_hash=block_hash)


# ─────────────────────────── RESULTS PAGE ────────────────────────────────────

@app.route('/results')
def results():
    candidates = get_candidate_results()
    total_votes = get_votes_cast()
    return render_template('results.html', candidates=candidates, total_votes=total_votes)


# ─────────────────────────── BLOCKCHAIN EXPLORER ────────────────────────────

@app.route('/blockchain')
def blockchain_explorer():
    chain_data = blockchain.get_chain_data()
    is_valid = blockchain.is_chain_valid()
    return render_template('blockchain.html', chain=chain_data, is_valid=is_valid)


# ─────────────────────────── ADMIN DASHBOARD ─────────────────────────────────

@app.route('/admin')
@admin_required
def admin():
    total_voters = get_voter_count()
    votes_cast = get_votes_cast()
    candidates = get_candidate_results()
    fraud_alerts = get_fraud_alerts()
    users = get_all_users()
    chain_length = blockchain.get_block_count()
    is_valid = blockchain.is_chain_valid()

    return render_template('admin.html',
                           total_voters=total_voters,
                           votes_cast=votes_cast,
                           candidates=candidates,
                           fraud_alerts=fraud_alerts,
                           users=users,
                           chain_length=chain_length,
                           is_valid=is_valid)


@app.route('/admin/candidate/add', methods=['POST'])
@admin_required
def add_candidate():
    name = request.form.get('name', '').strip()
    party = request.form.get('party', '').strip()
    description = request.form.get('description', '').strip()
    symbol = request.form.get('symbol', '🗳️').strip()
    if name and party:
        execute_query(
            "INSERT INTO candidates (name, party, symbol, description) VALUES (?,?,?,?)",
            (name, party, symbol, description), commit=True
        )
        flash(f'Candidate {name} added successfully.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/candidate/delete/<int:cid>', methods=['POST'])
@admin_required
def delete_candidate(cid):
    execute_query("DELETE FROM candidates WHERE id=?", (cid,), commit=True)
    flash('Candidate deleted.', 'info')
    return redirect(url_for('admin'))


# ─────────────────────────── API ENDPOINTS ───────────────────────────────────

@app.route('/api/results')
def api_results():
    candidates = get_candidate_results()
    return jsonify([dict(c) for c in candidates])


@app.route('/api/blockchain')
def api_blockchain():
    return jsonify({
        'chain': blockchain.get_chain_data(),
        'length': len(blockchain.chain),
        'is_valid': blockchain.is_chain_valid()
    })


@app.route('/api/fraud-check', methods=['POST'])
def api_fraud_check():
    data = request.json or {}
    result = fraud_detector.predict(data)
    return jsonify(result)


@app.route('/api/stats')
def api_stats():
    return jsonify({
        'total_voters': get_voter_count(),
        'votes_cast': get_votes_cast(),
        'blockchain_blocks': len(blockchain.chain),
        'chain_valid': blockchain.is_chain_valid()
    })


# ─────────────────────────── ERROR HANDLERS ──────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('404.html'), 500


if __name__ == '__main__':
    print("=" * 60)
    print("  VoteSphere - AI & Blockchain Secure Voting System")
    print("  Running at: http://127.0.0.1:5001")
    print("  Admin: admin@votesphere.gov / admin123")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5001)
