# echostack_module/routes.py

"""
EchoStack API Routes
FastAPI routes for the EchoStack reasoning system with live injection, monitoring, and vault synchronization.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import asyncio
import json
import os
import time
from datetime import datetime
from datetime import datetime

from .tracelogger import TraceLogger, LiveInjection, InjectionType, InjectionPriority
from .dashboard import Dashboard
from .vault_sync import VaultSynchronizer
from .alert_manager import AlertManager
from .vault_loader import load_seed_vault
from .trace_router import route_trace
from .echo_logic_filter import apply_logic_filter
# Import from parent directory
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from epistemic_filter import apply_epistemic_overlay
from .core_principles import get_core_principles

# Create router
router = APIRouter()

# Initialize core services
tracelogger = TraceLogger()
dashboard = Dashboard()
vault_sync = VaultSynchronizer()
alert_manager = AlertManager()

# Global service state
services_started = False

# Pydantic models for API
class EchoPayload(BaseModel):
    content: str
    priority: Optional[str] = "normal"
    metadata: Optional[Dict[str, Any]] = None

class InjectionRequest(BaseModel):
    injection_type: str
    payload: Dict[str, Any]
    priority: Optional[str] = "normal"

class ReasoningResult(BaseModel):
    original_payload: str
    reasoning_type: str
    logic_filter: Dict[str, Any]
    epistemic_overlay: Dict[str, Any]
    route: Dict[str, Any]
    vault_used: str
    confidence_score: float
    processing_time: float
    trace_id: str

def route_echo(payload: str) -> dict:
    """Route echo payload through logic filters"""
    return {
        "route": "default_logic",
        "seed": "seed_proverbs.json",
        "reasoning_type": "heuristic_overlay"
    }

def employ_vault_reasoning(payload: str, vault_data: Dict[str, Any], reasoning_type: str) -> Dict[str, Any]:
    """Employ the seed vault's philosophical framework in reasoning"""
    if not vault_data or "entries" not in vault_data:
        return {"error": "Vault data unavailable", "insights": []}

    payload_lower = payload.lower()
    insights = []
    applied_principles = []

    # Extract relevant entries based on reasoning type
    if reasoning_type == "logic_filter":
        # Ockham's Filter: Apply parsimony principles
        principles = [e for e in vault_data["entries"] if e.get("type") == "principle"]
        paradoxes = [e for e in vault_data["entries"] if e.get("type") == "paradox"]

        # Check for paradoxes in the payload
        for paradox in paradoxes:
            paradox_terms = paradox.get("term", "").lower()
            if paradox_terms in payload_lower:
                insights.append({
                    "paradox_detected": paradox["term"],
                    "definition": paradox.get("definition", ""),
                    "resolution": "Apply Ockham's principle of parsimony"
                })

        # Apply relevant principles
        for principle in principles:
            principle_examples = principle.get("examples", [])
            if any(example.lower() in payload_lower for example in principle_examples):
                applied_principles.append({
                    "principle": principle["term"],
                    "application": principle.get("definition", ""),
                    "relevance_score": 0.8
                })

    elif reasoning_type == "a_priori":
        # Hume/Kant frameworks for necessary truths
        principles = [e for e in vault_data["entries"] if e.get("type") == "principle"]
        for principle in principles:
            if "necessary" in payload_lower or "innate" in payload_lower:
                applied_principles.append({
                    "principle": principle["term"],
                    "application": "Analyzing a priori knowledge structures",
                    "relevance_score": 0.9
                })

    elif reasoning_type == "a_posteriori":
        # Empirical reasoning frameworks
        principles = [e for e in vault_data["entries"] if e.get("type") == "principle"]
        for principle in principles:
            if "cause" in payload_lower or "effect" in payload_lower:
                applied_principles.append({
                    "principle": principle["term"],
                    "application": "Applying empirical causal reasoning",
                    "relevance_score": 0.85
                })

    elif reasoning_type == "nonmonotonic":
        # Taleb's Antifragile framework for uncertainty and risk
        concepts = [e for e in vault_data["entries"] if e.get("type") == "concept"]
        for concept in concepts:
            concept_terms = concept.get("term", "").lower()
            if any(word in payload_lower for word in ["uncertainty", "risk", "black swan", "volatility", "chance"]):
                applied_principles.append({
                    "principle": concept["term"],
                    "application": "Applying antifragile risk management principles",
                    "relevance_score": 0.9
                })

    else:
        # Default heuristic reasoning
        entries = vault_data.get("entries", [])
        for entry in entries[:3]:  # Use first 3 entries as heuristics
            if "term" in entry:
                insights.append({
                    "heuristic": entry["term"],
                    "application": entry.get("definition", ""),
                    "confidence": 0.6
                })

    return {
        "vault_name": vault_data.get("vault_name", "Unknown"),
        "philosopher": vault_data.get("philosopher", "Unknown"),
        "reasoning_type": reasoning_type,
        "applied_principles": applied_principles,
        "insights": insights,
        "learning_principles": vault_data.get("learning_principles", []),
        "operational_context": vault_data.get("operational_context", {})
    }

def calculate_vault_confidence(logic_result: Dict, epistemic_result: Dict, vault_reasoning: Dict) -> float:
    """Calculate confidence score based on vault reasoning employment"""
    base_confidence = 0.5

    # Logic filter confidence
    if logic_result.get("principle_used") != "Unknown":
        base_confidence += 0.2

    # Epistemic overlay confidence
    if epistemic_result.get("reasoning_type") != "unknown":
        base_confidence += 0.2

    # Vault reasoning confidence
    vault_insights = vault_reasoning.get("insights", [])
    applied_principles = vault_reasoning.get("applied_principles", [])

    if vault_insights:
        base_confidence += 0.15
    if applied_principles:
        base_confidence += 0.15

    # Quality of vault application
    if len(applied_principles) > 1:
        base_confidence += 0.1

    return min(1.0, base_confidence)

async def process_echo_payload(payload: EchoPayload) -> ReasoningResult:
    """Process echo payload through the complete reasoning pipeline"""
    import time
    start_time = time.time()

    # Generate trace ID
    trace_id = f"reasoning_{int(time.time() * 1000)}"

    # Create trace injection for reasoning
    trace_injection = tracelogger.create_injection(
        injection_type=InjectionType.TRACE_OVERRIDE,
        payload={
            "trace_data": {
                "trace_id": f"reasoning_{int(time.time() * 1000)}",
                "stage": "input",
                "payload": payload.content,
                "priority": payload.priority,
                "metadata": payload.metadata
            }
        },
        target_module="reasoning_engine",
        priority=InjectionPriority.MEDIUM
    )

    # Inject the trace
    tracelogger.inject(trace_injection)

    # Apply logic filtering
    logic_result = apply_logic_filter(payload.content)

    # Apply epistemic overlay
    epistemic_result = apply_epistemic_overlay(payload.content)

    # Route the payload
    route_result = route_trace(payload.content)

    # Load appropriate vault and EMPLOY ITS REASONING FRAMEWORK
    vault_path = os.path.join(os.path.dirname(__file__), "..", "seed_logic_vault", route_result["vault"])
    vault_data = load_seed_vault(vault_path)

    # EMPLOY VAULT REASONING: Extract and apply philosophical framework
    vault_reasoning = employ_vault_reasoning(payload.content, vault_data, route_result["reasoning_type"])

    # Calculate confidence score based on vault employment
    confidence_score = calculate_vault_confidence(logic_result, epistemic_result, vault_reasoning)

    # Log processing result with vault reasoning
    result_injection = tracelogger.create_injection(
        injection_type=InjectionType.TRACE_OVERRIDE,
        payload={
            "trace_data": {
                "trace_id": f"reasoning_{int(time.time() * 1000)}",
                "stage": "processed",
                "logic_filter": logic_result,
                "epistemic_overlay": epistemic_result,
                "vault_reasoning": vault_reasoning,
                "route": route_result,
                "confidence_score": confidence_score,
                "processing_time": time.time() - start_time
            }
        },
        target_module="reasoning_engine",
        priority=InjectionPriority.MEDIUM
    )

    # Inject the result
    tracelogger.inject(result_injection)

    processing_time = time.time() - start_time

    return ReasoningResult(
        original_payload=payload.content,
        reasoning_type=route_result["reasoning_type"],
        logic_filter=logic_result,
        epistemic_overlay=epistemic_result,
        route=route_result,
        vault_used=route_result["vault"],
        confidence_score=confidence_score,
        processing_time=processing_time,
        trace_id=trace_id
    )

# API Routes
@router.get("/")
async def root():
    """Root endpoint with system status"""
    return {
        "message": "EchoStack Reasoning System v1.0.0",
        "status": "active",
        "protocol": "ICS-V2-2025-10-18",
        "services": {
            "tracelogger": services_started,
            "dashboard": services_started,
            "vault_sync": services_started,
            "alert_manager": services_started
        }
    }

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check core services
        health_status = {
            "status": "healthy",
            "services": {
                "tracelogger": tracelogger.running,
                "dashboard": dashboard.running if hasattr(dashboard, 'running') else False,
                "vault_sync": vault_sync.running if hasattr(vault_sync, 'running') else False,
                "alert_manager": alert_manager.running if hasattr(alert_manager, 'running') else False
            },
            "vaults_loaded": len(vault_sync.harmonizer_scores) if hasattr(vault_sync, 'harmonizer_scores') else 0,
            "active_alerts": len(alert_manager.active_alerts) if hasattr(alert_manager, 'active_alerts') else 0
        }

        # Determine overall health
        all_services_healthy = all(health_status["services"].values())
        health_status["status"] = "healthy" if all_services_healthy else "degraded"

        return JSONResponse(content=health_status, status_code=200 if all_services_healthy else 503)

    except Exception as e:
        return JSONResponse(
            content={"status": "unhealthy", "error": str(e)},
            status_code=503
        )

@router.post("/reason", response_model=ReasoningResult)
async def reason_payload(payload: EchoPayload):
    """Process a reasoning payload through the EchoStack pipeline"""
    try:
        result = await process_echo_payload(payload)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reasoning error: {str(e)}")

@router.post("/inject")
async def inject_trace(injection: InjectionRequest, background_tasks: BackgroundTasks):
    """Inject a trace into the live reasoning system"""
    try:
        live_injection = LiveInjection(
            injection_id=f"manual_{int(time.time() * 1000)}",
            injection_type=InjectionType(injection.injection_type),
            priority=InjectionPriority(injection.priority),
            payload=injection.payload,
            target_module="manual_injection",
            timestamp=datetime.now().isoformat()
        )

        # Add to injection queue
        tracelogger.inject(live_injection)

        return {
            "status": "injected",
            "injection_id": live_injection.injection_id,
            "type": injection.injection_type,
            "priority": injection.priority
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Injection error: {str(e)}")

@router.get("/dashboard")
async def get_dashboard():
    """Get current dashboard metrics"""
    try:
        metrics = dashboard.get_metric_snapshot()
        return {
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics,
            "mode": dashboard.mode
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dashboard error: {str(e)}")

@router.get("/vaults/status")
async def get_vault_status():
    """Get vault synchronization status"""
    try:
        status = vault_sync.get_sync_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vault status error: {str(e)}")

@router.post("/vaults/sync")
async def trigger_vault_sync(background_tasks: BackgroundTasks):
    """Trigger manual vault synchronization"""
    try:
        background_tasks.add_task(vault_sync.perform_sync)
        return {"status": "sync_started", "message": "Vault synchronization initiated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync error: {str(e)}")

@router.get("/alerts")
async def get_alerts():
    """Get current alert status"""
    try:
        status = alert_manager.get_alert_status()
        alerts = alert_manager.get_active_alerts()
        return {
            "status": status,
            "active_alerts": alerts
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alert status error: {str(e)}")

@router.get("/traces/{trace_id}")
async def get_trace(trace_id: str):
    """Get trace information by ID"""
    try:
        # Get injection history and search for the trace
        history = tracelogger.get_injection_history(100)
        for event in history:
            if event.get("injection_id") == trace_id:
                return event

        # Check active injections
        active = tracelogger.get_active_injections()
        for injection in active:
            if injection.get("injection_id") == trace_id:
                return injection

        raise HTTPException(status_code=404, detail="Trace not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trace retrieval error: {str(e)}")

@router.get("/metrics")
async def get_prometheus_metrics():
    """Prometheus metrics endpoint"""
    try:
        # This would integrate with prometheus_client for actual metrics
        # For now, return basic health metrics
        return JSONResponse(
            content={
                "echostack_system_health_score": 0.95,
                "echostack_active_cycles": len(tracelogger.get_active_injections()),
                "echostack_cpu_usage_percent": 15.2,
                "echostack_memory_usage_mb": 45.8,
                "echostack_error_rate_percent": 0.0,
                "echostack_response_time_p50_ms": 12.5
            },
            media_type="application/json"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Metrics error: {str(e)}")

@router.get("/principles")
async def get_principles():
    """Get core reasoning principles"""
    try:
        principles = get_core_principles()
        return {"principles": principles}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Principles error: {str(e)}")

@router.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global services_started
    try:
        # Start background services
        tracelogger.start()
        dashboard.start()
        vault_sync.start_synchronization()
        alert_manager.start_monitoring()

        services_started = True
        print("EchoStack services initialized successfully")

    except Exception as e:
        print(f"Failed to initialize EchoStack services: {e}")
        services_started = False

@router.on_event("shutdown")
async def shutdown_event():
    """Clean up services on shutdown"""
    try:
        tracelogger.stop()
        dashboard.stop()
        vault_sync.stop_synchronization()
        alert_manager.stop_monitoring()

        print("EchoStack services shut down successfully")

    except Exception as e:
        print(f"Error during EchoStack shutdown: {e}")
