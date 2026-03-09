"""
VoteSphere Blockchain Module
Custom blockchain implementation using SHA-256 hashing
"""

import hashlib
import json
import time
from datetime import datetime


class Block:
    """Represents a single block in the blockchain"""

    def __init__(self, block_index, voter_hash, vote, previous_hash, timestamp=None):
        self.block_index = block_index
        self.voter_hash = voter_hash
        self.vote = vote
        self.timestamp = timestamp or datetime.utcnow().isoformat()
        self.previous_hash = previous_hash
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        """Calculate SHA-256 hash of the block"""
        block_string = json.dumps({
            "block_index": self.block_index,
            "voter_hash": self.voter_hash,
            "vote": self.vote,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

    def to_dict(self):
        """Convert block to dictionary"""
        return {
            "block_index": self.block_index,
            "voter_hash": self.voter_hash,
            "vote": self.vote,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
            "hash": self.hash
        }


class VoteSphereBlockchain:
    """Custom blockchain for secure vote storage"""

    def __init__(self):
        self.chain = []
        self.create_genesis_block()

    def create_genesis_block(self):
        """Create the first block (genesis block) in the chain"""
        genesis = Block(
            block_index=0,
            voter_hash="0" * 64,
            vote="GENESIS_BLOCK",
            previous_hash="0" * 64,
            timestamp=datetime.utcnow().isoformat()
        )
        self.chain.append(genesis)
        return genesis

    def get_last_block(self):
        """Return the most recent block in the chain"""
        return self.chain[-1]

    def add_block(self, voter_hash, vote):
        """Add a new vote block to the blockchain"""
        previous_block = self.get_last_block()
        new_block = Block(
            block_index=len(self.chain),
            voter_hash=voter_hash,
            vote=vote,
            previous_hash=previous_block.hash
        )
        self.chain.append(new_block)
        return new_block

    def hash_block(self, block):
        """Return SHA-256 hash of a given block"""
        return block.calculate_hash()

    def is_chain_valid(self):
        """Validate the integrity of the entire blockchain"""
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            # Check if the current block's hash is valid
            if current.hash != current.calculate_hash():
                return False

            # Check if the chain links are correct
            if current.previous_hash != previous.hash:
                return False

        return True

    def get_chain_data(self):
        """Return all blocks as a list of dictionaries"""
        return [block.to_dict() for block in self.chain]

    def get_block_count(self):
        """Return total number of blocks (excluding genesis)"""
        return len(self.chain) - 1

    @staticmethod
    def hash_voter_id(voter_id, aadhaar):
        """Generate anonymized hash for voter identity"""
        combined = f"{voter_id}{aadhaar}{time.time()}"
        return hashlib.sha256(combined.encode()).hexdigest()


# Global blockchain instance
blockchain_instance = VoteSphereBlockchain()


def get_blockchain():
    """Return the global blockchain instance"""
    return blockchain_instance
