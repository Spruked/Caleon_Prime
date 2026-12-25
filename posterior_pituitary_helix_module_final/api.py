"""
Posterior Pituitary Helix Module API

FastAPI-based REST API for the posterior pituitary helix system.
Provides endpoints for system control, monitoring, and data retrieval.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import uvicorn
from datetime import datetime
import logging

# Import our core modules
from posterior_pituitary_helix import PosteriorPituitaryHelix, HormoneType, HelixState
from core_principles import CorePrinciples, PrincipleType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Posterior Pituitary Helix API",
    description="API for managing and monitoring the posterior pituitary helix system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Global system instances
helix_system = PosteriorPituitaryHelix()
core_principles = CorePrinciples()


# Pydantic models for API requests/responses
class StimulusRequest(BaseModel):
    """Request model for applying stimulus to the system"""
    strength: float = Field(..., ge=0.0, le=1.0, description="Stimulus strength (0-1)")
    stimulus_type: str = Field("osmotic", description="Type of stimulus")
    
    class Config:
        schema_extra = {
            "example": {
                "strength": 0.5,
                "stimulus_type": "osmotic"
            }
        }


class SystemConfig(BaseModel):
    """Request model for updating system configuration"""
    initial_activation: Optional[float] = Field(None, ge=0.0, le=1.0)
    decay_constant: Optional[float] = Field(None, ge=0.0, le=1.0)
    sensitivity: Optional[float] = Field(None, ge=0.0, le=2.0)
    
    class Config:
        schema_extra = {
            "example": {
                "initial_activation": 0.1,
                "decay_constant": 0.95,
                "sensitivity": 1.0
            }
        }


class SimulationRequest(BaseModel):
    """Request model for running system simulation"""
    steps: int = Field(100, ge=1, le=1000, description="Number of simulation steps")
    include_stimuli: bool = Field(False, description="Include random stimuli during simulation")
    
    class Config:
        schema_extra = {
            "example": {
                "steps": 100,
                "include_stimuli": False
            }
        }


class SystemStatusResponse(BaseModel):
    """Response model for system status"""
    timestamp: str
    activation_level: float
    hormone_concentrations: Dict[str, float]
    spiral_tension: float
    release_rate: float
    time_step: int
    history_length: int
    stability: Optional[float] = None


class HelixStateResponse(BaseModel):
    """Response model for helix state"""
    activation_level: float
    hormone_concentrations: Dict[str, float]
    spiral_tension: float
    release_rate: float
    timestamp: float


# API Routes

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Posterior Pituitary Helix API",
        "version": "1.0.0",
        "status": "active",
        "endpoints": {
            "docs": "/docs",
            "status": "/status",
            "stimulate": "/stimulate",
            "simulate": "/simulate"
        }
    }


@app.get("/status", response_model=SystemStatusResponse)
async def get_system_status():
    """Get current system status and parameters"""
    try:
        status = helix_system.get_system_status()
        
        # Calculate stability if we have enough history
        stability = None
        if len(helix_system.state_history) >= 10:
            activation_history = [state.activation_level for state in helix_system.state_history]
            stability = core_principles.calculate_system_stability(activation_history)
        
        return SystemStatusResponse(
            timestamp=datetime.now().isoformat(),
            activation_level=status["activation_level"],
            hormone_concentrations=status["hormone_concentrations"],
            spiral_tension=status["spiral_tension"],
            release_rate=status["release_rate"],
            time_step=status["time_step"],
            history_length=status["history_length"],
            stability=stability
        )
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/stimulate")
async def apply_stimulus(stimulus: StimulusRequest):
    """Apply a stimulus to the helix system"""
    try:
        # Validate stimulus type
        valid_types = ["osmotic", "neural", "hormonal"]
        if stimulus.stimulus_type not in valid_types:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid stimulus type. Must be one of: {valid_types}"
            )
        
        # Apply the stimulus
        helix_system.stimulate(stimulus.strength, stimulus.stimulus_type)
        
        # Update system state
        new_state = helix_system.update_state()
        
        logger.info(f"Applied {stimulus.stimulus_type} stimulus with strength {stimulus.strength}")
        
        return {
            "message": "Stimulus applied successfully",
            "stimulus": stimulus.dict(),
            "new_state": {
                "activation_level": new_state.activation_level,
                "spiral_tension": new_state.spiral_tension,
                "release_rate": new_state.release_rate
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error applying stimulus: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/simulate")
async def run_simulation(simulation: SimulationRequest):
    """Run a multi-step simulation of the helix system"""
    try:
        # Run the simulation
        dynamics = helix_system.get_helix_dynamics(simulation.steps)
        
        # Convert to response format
        simulation_results = []
        for state in dynamics:
            simulation_results.append(HelixStateResponse(
                activation_level=state.activation_level,
                hormone_concentrations={
                    hormone.value: concentration 
                    for hormone, concentration in state.hormone_concentrations.items()
                },
                spiral_tension=state.spiral_tension,
                release_rate=state.release_rate,
                timestamp=state.timestamp
            ))
        
        logger.info(f"Completed {simulation.steps}-step simulation")
        
        return {
            "message": "Simulation completed successfully",
            "parameters": simulation.dict(),
            "results": simulation_results,
            "summary": {
                "total_steps": len(simulation_results),
                "final_activation": simulation_results[-1].activation_level if simulation_results else 0,
                "peak_activation": max(result.activation_level for result in simulation_results) if simulation_results else 0,
                "average_release_rate": sum(result.release_rate for result in simulation_results) / len(simulation_results) if simulation_results else 0
            }
        }
    except Exception as e:
        logger.error(f"Error running simulation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/release")
async def simulate_hormone_release(duration: float = Field(1.0, ge=0.1, le=10.0)):
    """Simulate hormone release over a specified duration"""
    try:
        released_amounts = helix_system.release_hormones(duration)
        
        # Convert enum keys to strings
        released_amounts_str = {
            hormone.value: amount for hormone, amount in released_amounts.items()
        }
        
        logger.info(f"Simulated hormone release for {duration} time units")
        
        return {
            "message": "Hormone release simulated successfully",
            "duration": duration,
            "released_amounts": released_amounts_str,
            "remaining_concentrations": helix_system.get_system_status()["hormone_concentrations"]
        }
    except Exception as e:
        logger.error(f"Error simulating hormone release: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/reset")
async def reset_system():
    """Reset the helix system to initial conditions"""
    try:
        helix_system.reset()
        logger.info("System reset to initial conditions")
        
        return {
            "message": "System reset successfully",
            "status": helix_system.get_system_status()
        }
    except Exception as e:
        logger.error(f"Error resetting system: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/principles")
async def get_core_principles():
    """Get information about core system principles"""
    try:
        return {
            "principles": core_principles.principles,
            "constraints": core_principles.constraints,
            "thresholds": core_principles.thresholds
        }
    except Exception as e:
        logger.error(f"Error getting core principles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/principles/{principle_type}")
async def get_principles_by_type(principle_type: str):
    """Get principles of a specific type"""
    try:
        # Convert string to enum
        principle_enum = PrincipleType(principle_type.lower())
        matching_principles = core_principles.get_principle_by_type(principle_enum)
        
        return {
            "principle_type": principle_type,
            "matching_principles": matching_principles
        }
    except ValueError:
        valid_types = [pt.value for pt in PrincipleType]
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid principle type. Must be one of: {valid_types}"
        )
    except Exception as e:
        logger.error(f"Error getting principles by type: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/history")
async def get_system_history(limit: int = Field(100, ge=1, le=1000)):
    """Get system state history"""
    try:
        history = helix_system.state_history[-limit:] if helix_system.state_history else []
        
        history_response = []
        for state in history:
            history_response.append(HelixStateResponse(
                activation_level=state.activation_level,
                hormone_concentrations={
                    hormone.value: concentration 
                    for hormone, concentration in state.hormone_concentrations.items()
                },
                spiral_tension=state.spiral_tension,
                release_rate=state.release_rate,
                timestamp=state.timestamp
            ))
        
        return {
            "message": f"Retrieved {len(history_response)} historical states",
            "total_history_length": len(helix_system.state_history),
            "history": history_response
        }
    except Exception as e:
        logger.error(f"Error getting system history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system_active": True
    }


# Exception handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"message": "Endpoint not found", "detail": "The requested resource does not exist"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"message": "Internal server error", "detail": "An unexpected error occurred"}
    )


# Application startup/shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    logger.info("Posterior Pituitary Helix API starting up...")
    logger.info("System initialized successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Posterior Pituitary Helix API shutting down...")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")