"""
Calecon Dashboard - Test Registry
The Eternal Testbed's Verdict & Trace Storage System

Tracks verdicts, lineage, symbolic weights, and glyph patterns
across module executions with full provenance and trace capabilities.

Author: Calecon Dashboard System  
Version: 1.0
"""

import json
import time
import sqlite3
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

# Configure logging
logger = logging.getLogger(__name__)

@dataclass 
class VerdictEntry:
    """Individual verdict record with full metadata."""
    id: str
    module_id: str
    module_name: str
    cycle: int
    guide: str
    seeds: List[str]
    decision: str
    timestamp: int
    glyph: Optional[str]
    symbolic_weight: float
    lineage_hash: str
    execution_id: str
    session_id: Optional[str]
    metadata: Dict[str, Any]

@dataclass
class ExecutionTrace:
    """Complete execution trace for a module run."""
    execution_id: str
    module_id: str
    module_name: str
    start_time: int
    end_time: Optional[int]
    total_cycles: int
    verdicts_count: int
    text_output: str
    status: str  # "running", "completed", "failed"
    error_message: Optional[str]
    lineage_chain: List[str]
    session_context: Dict[str, Any]

@dataclass
class GlyphPattern:
    """Glyph pattern analysis for symbolic tracking."""
    glyph: str
    frequency: int
    modules: Set[str]
    first_seen: int
    last_seen: int
    associated_decisions: Set[str]
    symbolic_strength: float

class TestRegistry:
    """
    The Eternal Testbed Registry
    
    Stores and analyzes verdict patterns, lineage traces, and symbolic weights
    to provide deep insights into module behavior and decision patterns.
    """
    
    def __init__(self, db_path: str = "calecon_registry.db"):
        self.db_path = Path(db_path)
        self.session_id = self._generate_session_id()
        self._init_database()
        logger.info(f"📊 Test Registry initialized - Session: {self.session_id}")
    
    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = int(time.time() * 1000)
        return f"session_{timestamp}_{hashlib.md5(str(timestamp).encode()).hexdigest()[:8]}"
    
    def _init_database(self):
        """Initialize SQLite database with required tables."""
        with sqlite3.connect(self.db_path) as conn:
            # Verdicts table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS verdicts (
                    id TEXT PRIMARY KEY,
                    module_id TEXT NOT NULL,
                    module_name TEXT NOT NULL,
                    cycle INTEGER NOT NULL,
                    guide TEXT NOT NULL,
                    seeds TEXT NOT NULL,  -- JSON array
                    decision TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    glyph TEXT,
                    symbolic_weight REAL NOT NULL,
                    lineage_hash TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    session_id TEXT,
                    metadata TEXT,  -- JSON
                    created_at INTEGER NOT NULL
                )
            """)
            
            # Execution traces table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS execution_traces (
                    execution_id TEXT PRIMARY KEY,
                    module_id TEXT NOT NULL,
                    module_name TEXT NOT NULL,
                    start_time INTEGER NOT NULL,
                    end_time INTEGER,
                    total_cycles INTEGER NOT NULL,
                    verdicts_count INTEGER NOT NULL,
                    text_output TEXT,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    lineage_chain TEXT,  -- JSON array
                    session_context TEXT,  -- JSON
                    session_id TEXT,
                    created_at INTEGER NOT NULL
                )
            """)
            
            # Glyph patterns table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS glyph_patterns (
                    glyph TEXT PRIMARY KEY,
                    frequency INTEGER NOT NULL,
                    modules TEXT NOT NULL,  -- JSON array
                    first_seen INTEGER NOT NULL,
                    last_seen INTEGER NOT NULL,
                    associated_decisions TEXT NOT NULL,  -- JSON array
                    symbolic_strength REAL NOT NULL,
                    updated_at INTEGER NOT NULL
                )
            """)
            
            # Create indexes for performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_verdicts_module ON verdicts(module_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_verdicts_timestamp ON verdicts(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_verdicts_glyph ON verdicts(glyph)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_module ON execution_traces(module_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_session ON execution_traces(session_id)")
            
            conn.commit()
    
    def start_execution(self, module_id: str, module_name: str, 
                       session_context: Optional[Dict[str, Any]] = None) -> str:
        """
        Start tracking a new module execution.
        
        Args:
            module_id: Module identifier
            module_name: Human-readable module name
            session_context: Optional context information
            
        Returns:
            Unique execution ID
        """
        execution_id = f"exec_{int(time.time() * 1000)}_{hashlib.md5(f'{module_id}{time.time()}'.encode()).hexdigest()[:8]}"
        
        trace = ExecutionTrace(
            execution_id=execution_id,
            module_id=module_id,
            module_name=module_name,
            start_time=int(time.time() * 1000),
            end_time=None,
            total_cycles=0,
            verdicts_count=0,
            text_output="",
            status="running",
            error_message=None,
            lineage_chain=[],
            session_context=session_context or {}
        )
        
        self._store_execution_trace(trace)
        logger.info(f"🚀 Started execution tracking: {execution_id} for {module_name}")
        
        return execution_id
    
    def record_verdict(self, execution_id: str, verdict_data: Dict[str, Any]) -> str:
        """
        Record a verdict from module execution.
        
        Args:
            execution_id: Execution identifier
            verdict_data: Verdict information
            
        Returns:
            Verdict ID
        """
        # Generate unique verdict ID
        verdict_id = f"verdict_{int(time.time() * 1000)}_{hashlib.md5(json.dumps(verdict_data, sort_keys=True).encode()).hexdigest()[:8]}"
        
        # Calculate symbolic weight
        symbolic_weight = self._calculate_symbolic_weight(verdict_data)
        
        # Generate lineage hash
        lineage_hash = self._generate_lineage_hash(verdict_data, execution_id)
        
        # Create verdict entry
        verdict = VerdictEntry(
            id=verdict_id,
            module_id=verdict_data.get("module_id", "unknown"),
            module_name=verdict_data.get("module_name", "Unknown"),
            cycle=verdict_data.get("cycle", 0),
            guide=verdict_data.get("guide", "unknown"),
            seeds=verdict_data.get("seeds", []),
            decision=verdict_data.get("decision", "unknown"),
            timestamp=verdict_data.get("timestamp", int(time.time() * 1000)),
            glyph=verdict_data.get("glyph"),
            symbolic_weight=symbolic_weight,
            lineage_hash=lineage_hash,
            execution_id=execution_id,
            session_id=self.session_id,
            metadata=verdict_data.get("metadata", {})
        )
        
        # Store verdict
        self._store_verdict(verdict)
        
        # Update glyph patterns if glyph present
        if verdict.glyph:
            self._update_glyph_patterns(verdict)
        
        logger.debug(f"📝 Recorded verdict: {verdict_id} - {verdict.decision} via {verdict.guide}")
        
        return verdict_id
    
    def complete_execution(self, execution_id: str, text_output: str, 
                          verdicts: List[Dict[str, Any]], status: str = "completed",
                          error_message: Optional[str] = None) -> bool:
        """
        Complete an execution trace with final results.
        
        Args:
            execution_id: Execution identifier
            text_output: Final text output from execution
            verdicts: List of all verdicts from execution
            status: Final status ("completed" or "failed")
            error_message: Optional error message if failed
            
        Returns:
            True if successful
        """
        try:
            # Record all verdicts
            verdict_ids = []
            for verdict_data in verdicts:
                verdict_id = self.record_verdict(execution_id, verdict_data)
                verdict_ids.append(verdict_id)
            
            # Update execution trace
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE execution_traces 
                    SET end_time = ?, total_cycles = ?, verdicts_count = ?,
                        text_output = ?, status = ?, error_message = ?
                    WHERE execution_id = ?
                """, (
                    int(time.time() * 1000),
                    len(verdicts),
                    len(verdict_ids),
                    text_output,
                    status,
                    error_message,
                    execution_id
                ))
                conn.commit()
            
            logger.info(f"✅ Completed execution: {execution_id} - {len(verdict_ids)} verdicts recorded")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to complete execution {execution_id}: {e}")
            return False
    
    def _calculate_symbolic_weight(self, verdict_data: Dict[str, Any]) -> float:
        """Calculate symbolic weight based on verdict characteristics."""
        weight = 1.0
        
        # Weight by number of seeds
        seeds = verdict_data.get("seeds", [])
        weight += len(seeds) * 0.1
        
        # Weight by glyph presence and type
        glyph = verdict_data.get("glyph", "")
        if glyph:
            weight += 0.5
            if "override" in glyph.lower():
                weight += 0.3
            if "helix" in glyph.lower():
                weight += 0.4
        
        # Weight by guide authority
        guide = verdict_data.get("guide", "").lower()
        if guide in ["kant", "aristotle", "plato"]:
            weight += 0.3
        elif guide in ["locke", "hume", "mill"]:
            weight += 0.2
        
        # Weight by decision complexity
        decision = verdict_data.get("decision", "")
        if len(decision) > 10:
            weight += 0.1
        
        return round(weight, 3)
    
    def _generate_lineage_hash(self, verdict_data: Dict[str, Any], execution_id: str) -> str:
        """Generate lineage hash for tracing decision ancestry."""
        lineage_components = [
            execution_id,
            verdict_data.get("module_id", ""),
            verdict_data.get("guide", ""),
            str(sorted(verdict_data.get("seeds", []))),
            verdict_data.get("decision", "")
        ]
        
        lineage_string = "|".join(lineage_components)
        return hashlib.sha256(lineage_string.encode()).hexdigest()[:16]
    
    def _store_verdict(self, verdict: VerdictEntry):
        """Store verdict in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO verdicts (
                    id, module_id, module_name, cycle, guide, seeds, decision,
                    timestamp, glyph, symbolic_weight, lineage_hash, execution_id,
                    session_id, metadata, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                verdict.id, verdict.module_id, verdict.module_name, verdict.cycle,
                verdict.guide, json.dumps(verdict.seeds), verdict.decision,
                verdict.timestamp, verdict.glyph, verdict.symbolic_weight,
                verdict.lineage_hash, verdict.execution_id, verdict.session_id,
                json.dumps(verdict.metadata), int(time.time() * 1000)
            ))
            conn.commit()
    
    def _store_execution_trace(self, trace: ExecutionTrace):
        """Store execution trace in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO execution_traces (
                    execution_id, module_id, module_name, start_time, end_time,
                    total_cycles, verdicts_count, text_output, status, error_message,
                    lineage_chain, session_context, session_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trace.execution_id, trace.module_id, trace.module_name,
                trace.start_time, trace.end_time, trace.total_cycles,
                trace.verdicts_count, trace.text_output, trace.status,
                trace.error_message, json.dumps(trace.lineage_chain),
                json.dumps(trace.session_context), self.session_id,
                int(time.time() * 1000)
            ))
            conn.commit()
    
    def _update_glyph_patterns(self, verdict: VerdictEntry):
        """Update glyph pattern analysis."""
        with sqlite3.connect(self.db_path) as conn:
            # Check if glyph pattern exists
            cursor = conn.execute("SELECT * FROM glyph_patterns WHERE glyph = ?", (verdict.glyph,))
            existing = cursor.fetchone()
            
            current_time = int(time.time() * 1000)
            
            if existing:
                # Update existing pattern
                modules = set(json.loads(existing[2]))
                modules.add(verdict.module_id)
                
                decisions = set(json.loads(existing[5]))
                decisions.add(verdict.decision)
                
                # Update symbolic strength (weighted average)
                new_frequency = existing[1] + 1
                new_strength = ((existing[6] * existing[1]) + verdict.symbolic_weight) / new_frequency
                
                conn.execute("""
                    UPDATE glyph_patterns 
                    SET frequency = ?, modules = ?, last_seen = ?,
                        associated_decisions = ?, symbolic_strength = ?, updated_at = ?
                    WHERE glyph = ?
                """, (
                    new_frequency, json.dumps(list(modules)), current_time,
                    json.dumps(list(decisions)), round(new_strength, 3), current_time,
                    verdict.glyph
                ))
            else:
                # Create new pattern
                conn.execute("""
                    INSERT INTO glyph_patterns (
                        glyph, frequency, modules, first_seen, last_seen,
                        associated_decisions, symbolic_strength, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    verdict.glyph, 1, json.dumps([verdict.module_id]),
                    current_time, current_time, json.dumps([verdict.decision]),
                    verdict.symbolic_weight, current_time
                ))
            
            conn.commit()
    
    def get_verdicts(self, module_id: Optional[str] = None, 
                    execution_id: Optional[str] = None,
                    glyph: Optional[str] = None,
                    limit: int = 100) -> List[Dict[str, Any]]:
        """
        Retrieve verdicts with optional filtering.
        
        Args:
            module_id: Filter by module
            execution_id: Filter by execution
            glyph: Filter by glyph
            limit: Maximum results
            
        Returns:
            List of verdict dictionaries
        """
        query = "SELECT * FROM verdicts WHERE 1=1"
        params = []
        
        if module_id:
            query += " AND module_id = ?"
            params.append(module_id)
        
        if execution_id:
            query += " AND execution_id = ?"
            params.append(execution_id)
        
        if glyph:
            query += " AND glyph = ?"
            params.append(glyph)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(query, params)
            columns = [description[0] for description in cursor.description]
            
            verdicts = []
            for row in cursor.fetchall():
                verdict_dict = dict(zip(columns, row))
                # Parse JSON fields
                verdict_dict['seeds'] = json.loads(verdict_dict['seeds'])
                verdict_dict['metadata'] = json.loads(verdict_dict['metadata'] or '{}')
                verdicts.append(verdict_dict)
            
            return verdicts
    
    def get_execution_traces(self, module_id: Optional[str] = None,
                           session_id: Optional[str] = None,
                           limit: int = 50) -> List[Dict[str, Any]]:
        """
        Retrieve execution traces with optional filtering.
        
        Args:
            module_id: Filter by module
            session_id: Filter by session
            limit: Maximum results
            
        Returns:
            List of execution trace dictionaries
        """
        query = "SELECT * FROM execution_traces WHERE 1=1"
        params = []
        
        if module_id:
            query += " AND module_id = ?"
            params.append(module_id)
        
        if session_id:
            query += " AND session_id = ?"
            params.append(session_id)
        
        query += " ORDER BY start_time DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(query, params)
            columns = [description[0] for description in cursor.description]
            
            traces = []
            for row in cursor.fetchall():
                trace_dict = dict(zip(columns, row))
                # Parse JSON fields
                trace_dict['lineage_chain'] = json.loads(trace_dict['lineage_chain'] or '[]')
                trace_dict['session_context'] = json.loads(trace_dict['session_context'] or '{}')
                traces.append(trace_dict)
            
            return traces
    
    def get_glyph_analysis(self, top_n: int = 20) -> List[Dict[str, Any]]:
        """
        Get analysis of glyph patterns.
        
        Args:
            top_n: Number of top patterns to return
            
        Returns:
            List of glyph pattern dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM glyph_patterns 
                ORDER BY symbolic_strength DESC, frequency DESC
                LIMIT ?
            """, (top_n,))
            
            columns = [description[0] for description in cursor.description]
            
            patterns = []
            for row in cursor.fetchall():
                pattern_dict = dict(zip(columns, row))
                # Parse JSON fields
                pattern_dict['modules'] = json.loads(pattern_dict['modules'])
                pattern_dict['associated_decisions'] = json.loads(pattern_dict['associated_decisions'])
                patterns.append(pattern_dict)
            
            return patterns
    
    def get_lineage_tree(self, lineage_hash: str, depth: int = 5) -> Dict[str, Any]:
        """
        Build lineage tree for a specific verdict trace.
        
        Args:
            lineage_hash: Starting lineage hash
            depth: Maximum tree depth
            
        Returns:
            Lineage tree structure
        """
        with sqlite3.connect(self.db_path) as conn:
            # Get root verdict
            cursor = conn.execute("""
                SELECT * FROM verdicts WHERE lineage_hash = ?
            """, (lineage_hash,))
            
            root_row = cursor.fetchone()
            if not root_row:
                return {"error": "Lineage hash not found"}
            
            columns = [description[0] for description in cursor.description]
            root_verdict = dict(zip(columns, root_row))
            root_verdict['seeds'] = json.loads(root_verdict['seeds'])
            root_verdict['metadata'] = json.loads(root_verdict['metadata'] or '{}')
            
            # Build tree structure
            tree = {
                "root": root_verdict,
                "children": [],
                "depth": 0,
                "total_descendants": 0
            }
            
            # TODO: Implement full lineage tree traversal
            # For now, return basic structure
            
            return tree
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """
        Get overall registry statistics.
        
        Returns:
            Registry statistics dictionary
        """
        with sqlite3.connect(self.db_path) as conn:
            # Count totals
            verdict_count = conn.execute("SELECT COUNT(*) FROM verdicts").fetchone()[0]
            execution_count = conn.execute("SELECT COUNT(*) FROM execution_traces").fetchone()[0]
            glyph_count = conn.execute("SELECT COUNT(*) FROM glyph_patterns").fetchone()[0]
            
            # Recent activity
            recent_executions = conn.execute("""
                SELECT COUNT(*) FROM execution_traces 
                WHERE start_time > ?
            """, (int(time.time() * 1000) - (24 * 60 * 60 * 1000),)).fetchone()[0]
            
            # Top modules
            top_modules = conn.execute("""
                SELECT module_id, COUNT(*) as execution_count
                FROM execution_traces
                GROUP BY module_id
                ORDER BY execution_count DESC
                LIMIT 5
            """).fetchall()
            
            # Session info
            session_executions = conn.execute("""
                SELECT COUNT(*) FROM execution_traces WHERE session_id = ?
            """, (self.session_id,)).fetchone()[0]
            
            return {
                "total_verdicts": verdict_count,
                "total_executions": execution_count,
                "total_glyph_patterns": glyph_count,
                "recent_executions_24h": recent_executions,
                "top_modules": [{"module_id": m[0], "executions": m[1]} for m in top_modules],
                "current_session": {
                    "session_id": self.session_id,
                    "executions": session_executions
                },
                "database_path": str(self.db_path),
                "timestamp": int(time.time() * 1000)
            }

# Global registry instance
test_registry = TestRegistry()

# Convenience functions for FastAPI integration
def start_execution_tracking(module_id: str, module_name: str, 
                           session_context: Optional[Dict[str, Any]] = None) -> str:
    """Start execution tracking - FastAPI endpoint function."""
    return test_registry.start_execution(module_id, module_name, session_context)

def record_module_verdict(execution_id: str, verdict_data: Dict[str, Any]) -> str:
    """Record verdict - FastAPI endpoint function."""
    return test_registry.record_verdict(execution_id, verdict_data)

def complete_module_execution(execution_id: str, text_output: str,
                            verdicts: List[Dict[str, Any]], status: str = "completed",
                            error_message: Optional[str] = None) -> Dict[str, Any]:
    """Complete execution - FastAPI endpoint function."""
    success = test_registry.complete_execution(execution_id, text_output, verdicts, status, error_message)
    return {"success": success, "execution_id": execution_id}

def get_verdict_history(module_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
    """Get verdict history - FastAPI endpoint function."""
    return test_registry.get_verdicts(module_id=module_id, limit=limit)

def get_execution_history(module_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Get execution history - FastAPI endpoint function."""
    return test_registry.get_execution_traces(module_id=module_id, limit=limit)

def get_glyph_patterns(top_n: int = 20) -> List[Dict[str, Any]]:
    """Get glyph patterns - FastAPI endpoint function."""
    return test_registry.get_glyph_analysis(top_n=top_n)

def get_lineage_analysis(lineage_hash: str) -> Dict[str, Any]:
    """Get lineage analysis - FastAPI endpoint function."""
    return test_registry.get_lineage_tree(lineage_hash)

def get_dashboard_stats() -> Dict[str, Any]:
    """Get dashboard statistics - FastAPI endpoint function."""
    return test_registry.get_registry_stats()

if __name__ == "__main__":
    # CLI interface for testing
    import argparse
    
    parser = argparse.ArgumentParser(description="Calecon Test Registry CLI")
    parser.add_argument("command", choices=["stats", "verdicts", "traces", "glyphs"])
    parser.add_argument("--module", "-m", help="Module ID filter")
    parser.add_argument("--limit", "-l", type=int, default=10, help="Result limit")
    
    args = parser.parse_args()
    
    if args.command == "stats":
        stats = get_dashboard_stats()
        print(json.dumps(stats, indent=2))
        
    elif args.command == "verdicts":
        verdicts = get_verdict_history(module_id=args.module, limit=args.limit)
        print(json.dumps(verdicts, indent=2))
        
    elif args.command == "traces":
        traces = get_execution_history(module_id=args.module, limit=args.limit)
        print(json.dumps(traces, indent=2))
        
    elif args.command == "glyphs":
        patterns = get_glyph_patterns(top_n=args.limit)
        print(json.dumps(patterns, indent=2))