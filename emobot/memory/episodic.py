import os
import json
import time
import random
import sqlite3
import threading
from contextlib import contextmanager
from emobot.config_validator import config_validator

class EpisodicMemory:
    def __init__(self, session_id: str = None, storage_path=None):
        self.session_id = session_id or "default"
        if storage_path is None:
            base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
            self.storage_path = os.path.join(base_dir, f"episodes_{self.session_id}.db")
        else:
            self.storage_path = storage_path

        self.episodes = []
        self._lock = threading.Lock()
        self._connection_pool = []
        self._pool_lock = threading.Lock()
        self._max_connections = 2
        self._init_db()
        self._load()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections with pooling"""
        conn = None
        try:
            # Try to get connection from pool
            with self._pool_lock:
                if self._connection_pool:
                    conn = self._connection_pool.pop()
                else:
                    conn = sqlite3.connect(self.storage_path, check_same_thread=False)
            
            yield conn
            
        except Exception as e:
            print(f"Database error: {e}")
            raise
        finally:
            # Return connection to pool or close it
            if conn:
                with self._pool_lock:
                    if len(self._connection_pool) < self._max_connections:
                        self._connection_pool.append(conn)
                    else:
                        conn.close()
    
    def close_all_connections(self):
        """Close all database connections"""
        with self._pool_lock:
            for conn in self._connection_pool:
                try:
                    conn.close()
                except:
                    pass
            self._connection_pool.clear()

    def _init_db(self):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS memory_episodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    type TEXT,
                    context TEXT,
                    state_snapshot TEXT
                )
            ''')
            conn.commit()

    def _load(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT timestamp, type, context, state_snapshot FROM memory_episodes ORDER BY timestamp ASC")
                rows = cursor.fetchall()
            
            self.episodes = []
            for row in rows:
                try:
                    snapshot = json.loads(row[3])
                except Exception:
                    snapshot = {}
                self.episodes.append({
                    "timestamp": row[0],
                    "type": row[1],
                    "context": row[2],
                    "state_snapshot": snapshot
                })
        except Exception as e:
            print(f"Error loading episodes: {e}")
            self.episodes = []

    def _save(self, episode):
        try:
            snap_str = json.dumps(episode.get("state_snapshot", {}))
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO memory_episodes (timestamp, type, context, state_snapshot) VALUES (?, ?, ?, ?)",
                    (episode.get("timestamp"), episode.get("type"), episode.get("context"), snap_str)
                )
                conn.commit()
        except Exception as e:
            print(f"Error saving episode: {e}")

    def record_episode(self, event_type, context, state_snapshot):
        # Record a flashbulb memory
        episode = {
            "timestamp": time.time(),
            "type": event_type,
            "context": context,
            "state_snapshot": state_snapshot
        }
        self.episodes.append(episode)
        self._save(episode)

    def get_trauma_multiplier(self):
        # Returns a multiplier (1.0 to 1.5) increasing Tensin generation if abused often.
        abuse = sum(1 for ep in self.episodes if ep.get("type") in ["severe_abuse", "panic_attack"])
        return min(1.5, 1.0 + (abuse * 0.1))

    def get_trust_multiplier(self):
        # Returns a modifier (0.5 to 1.5) affecting Bondin.
        bonding = sum(1 for ep in self.episodes if ep.get("type") == "deep_bonding")
        abuse = sum(1 for ep in self.episodes if ep.get("type") in ["severe_abuse", "panic_attack"])
        val = 1.0 + (bonding * 0.1) - (abuse * 0.1)
        return max(0.5, min(1.5, val))

    def get_delta_sensitivity_multiplier(self):
        # Returns a multiplier (0.5 to 2.0) that scales how much NEW input affects emotions.
        # Trauma makes new stress more impactful; bonding makes new warmth more impactful.
        # This creates path-dependent emotional response (not stateless).
        trauma_events = sum(1 for ep in self.episodes if ep.get("type") in ["severe_abuse", "abandonment"])
        bonding_events = sum(1 for ep in self.episodes if ep.get("type") == "deep_bonding")
        panic_events = sum(1 for ep in self.episodes if ep.get("type") == "panic_attack")

        # Trauma sensitizes the system to stress
        trauma_sensitivity = 1.0 + (trauma_events * 0.15) + (panic_events * 0.1)
        # Bonding dampens reactivity (feels safer)
        bonding_dampening = max(0.8, 1.0 - (bonding_events * 0.1))

        return min(2.0, trauma_sensitivity * bonding_dampening)

    def get_relevant_memory(self, current_state_dict):
        # Specific Event Recall: Resurface a past meaningful interaction if the 
        # bot feels similarly right now (e.g. remembering a time they felt close to the user).
        if not self.episodes:
            return None

        # Sort memories to surface recent or particularly relevant matching states
        # A simple heuristic: match dominant emotional polarity
        dominant_trait = max(current_state_dict.items(), key=lambda x: x[1])[0]
        
        matches = []
        for ep in self.episodes[-20:]:  # Look at recent 20 flashbulb memories
            snap = ep.get("state_snapshot", {})
            if dominant_trait in snap and snap[dominant_trait] > 0.7:
                matches.append(ep)
        
        # Return a random matching relevant memory (10% chance to surface one if matches exist)
        if matches and random.random() < 0.3:
            chosen = random.choice(matches)
            days_ago = int((time.time() - chosen["timestamp"]) / 86400)
            time_str = f"{days_ago} days ago" if days_ago > 0 else "recently"
            return f"(Remembers when user said '{chosen['context']}' {time_str} which made them feel {chosen['type'].replace('_', ' ')})"
        
        return None

    def check_and_record(self, text, current_state):
        # Evaluate current state and drop a new memory if thresholds are crossed.
        
        # Don"t spam duplicate events within a 2-minute window
        if self.episodes and (time.time() - self.episodes[-1]["timestamp"] < 120):
            return None

        tensin = current_state.get("tensin", 0)
        bondin = current_state.get("bondin", 1)
        rushite = current_state.get("rushite", 0)
        calmos = current_state.get("calmos", 0)
        luminos = current_state.get("luminos", 0)

        # Flashbulb Memory Thresholds
        if tensin > 0.85 and bondin < 0.2:
            self.record_episode("severe_abuse", text, current_state.copy())
            return "severe_abuse"
        
        if rushite > 0.9:
            self.record_episode("panic_attack", text, current_state.copy())
            return "panic_attack"
            
        if bondin > 0.85 and calmos > 0.8:
            self.record_episode("deep_bonding", text, current_state.copy())
            return "deep_bonding"

        if luminos > 0.85 and rushite > 0.6:
            self.record_episode("hyper_excited", text, current_state.copy())
            return "hyper_excited"

        if luminos < 0.2 and calmos < 0.2 and tensin > 0.7:
            self.record_episode("depressive_episode", text, current_state.copy())
            return "depressive_episode"

        return None
