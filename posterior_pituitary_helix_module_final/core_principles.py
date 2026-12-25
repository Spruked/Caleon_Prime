"""
Core Principles Module

This module defines the fundamental principles and constants that govern
the posterior pituitary helix system behavior and dynamics.
"""

from typing import Dict, Any, List, Tuple
from enum import Enum
import math


class PrincipleType(Enum):
    """Types of core principles in the system"""
    HOMEOSTATIC = "homeostatic"
    REGULATORY = "regulatory" 
    DYNAMIC = "dynamic"
    FEEDBACK = "feedback"


class CorePrinciples:
    """
    Defines the core principles governing the posterior pituitary helix system.
    
    This class encapsulates the fundamental biological and mathematical
    principles that drive hormone regulation and release mechanisms.
    """
    
    # Physical constants
    BOLTZMANN_CONSTANT = 1.38e-23  # J/K
    AVOGADRO_NUMBER = 6.022e23     # mol^-1
    
    # Biological constants
    PHYSIOLOGICAL_TEMP = 310.15     # K (37°C)
    BLOOD_PH = 7.4
    OSMOLALITY_NORMAL = 280         # mOsm/kg
    
    # Helix-specific parameters
    SPIRAL_PITCH = 3.4              # Angstroms per turn
    HELIX_DIAMETER = 12.0           # Angstroms
    TURN_ANGLE = 36.0               # degrees per residue
    
    def __init__(self):
        """Initialize core principles with default parameters"""
        self.principles = self._initialize_principles()
        self.constraints = self._initialize_constraints()
        self.thresholds = self._initialize_thresholds()
    
    def _initialize_principles(self) -> Dict[str, Dict[str, Any]]:
        """Initialize fundamental system principles"""
        return {
            "homeostasis": {
                "type": PrincipleType.HOMEOSTATIC,
                "description": "Maintenance of internal equilibrium",
                "target_range": (0.4, 0.6),
                "correction_factor": 0.1,
                "priority": 1
            },
            "negative_feedback": {
                "type": PrincipleType.FEEDBACK,
                "description": "Inhibitory feedback loop regulation",
                "sensitivity": 0.8,
                "delay_steps": 3,
                "priority": 2
            },
            "positive_feedback": {
                "type": PrincipleType.FEEDBACK,
                "description": "Amplifying feedback loop regulation",
                "sensitivity": 1.2,
                "delay_steps": 1,
                "priority": 3
            },
            "adaptive_response": {
                "type": PrincipleType.DYNAMIC,
                "description": "System adaptation to sustained stimuli",
                "adaptation_rate": 0.05,
                "memory_duration": 50,
                "priority": 4
            },
            "oscillatory_dynamics": {
                "type": PrincipleType.DYNAMIC,
                "description": "Natural oscillation patterns",
                "base_frequency": 0.1,
                "amplitude_decay": 0.98,
                "priority": 5
            }
        }
    
    def _initialize_constraints(self) -> Dict[str, Dict[str, Any]]:
        """Initialize system constraints and boundaries"""
        return {
            "activation_bounds": {
                "min": 0.0,
                "max": 1.0,
                "description": "Activation level boundaries"
            },
            "hormone_concentration_bounds": {
                "vasopressin": {"min": 0.0, "max": 200.0},  # ng/mL
                "oxytocin": {"min": 0.0, "max": 150.0},     # ng/mL
                "description": "Physiological hormone concentration ranges"
            },
            "release_rate_bounds": {
                "min": 0.0,
                "max": 10.0,
                "description": "Maximum sustainable release rate"
            },
            "spiral_tension_bounds": {
                "min": 0.0,
                "max": 1.0,
                "description": "Normalized spiral tension limits"
            }
        }
    
    def _initialize_thresholds(self) -> Dict[str, float]:
        """Initialize critical system thresholds"""
        return {
            "activation_threshold": 0.3,
            "release_threshold": 0.5,
            "saturation_threshold": 0.9,
            "depletion_threshold": 0.1,
            "emergency_threshold": 0.95,
            "recovery_threshold": 0.2
        }
    
    def apply_homeostatic_principle(self, current_value: float, 
                                   target_range: Tuple[float, float]) -> float:
        """
        Apply homeostatic regulation to bring value within target range.
        
        Args:
            current_value: Current system value
            target_range: Tuple of (min, max) target values
            
        Returns:
            Corrected value after homeostatic adjustment
        """
        min_target, max_target = target_range
        correction_factor = self.principles["homeostasis"]["correction_factor"]
        
        if current_value < min_target:
            # Below target - increase
            correction = (min_target - current_value) * correction_factor
            return current_value + correction
        elif current_value > max_target:
            # Above target - decrease
            correction = (current_value - max_target) * correction_factor
            return current_value - correction
        else:
            # Within target range - minor adjustment toward center
            center = (min_target + max_target) / 2
            correction = (center - current_value) * correction_factor * 0.1
            return current_value + correction
    
    def calculate_feedback_response(self, 
                                  stimulus: float,
                                  feedback_type: str = "negative") -> float:
        """
        Calculate feedback response based on stimulus.
        
        Args:
            stimulus: Input stimulus strength
            feedback_type: Type of feedback ("negative" or "positive")
            
        Returns:
            Feedback response magnitude
        """
        if feedback_type == "negative":
            principle = self.principles["negative_feedback"]
            # Negative feedback reduces response as stimulus increases
            response = stimulus * (1 - principle["sensitivity"] * stimulus)
        elif feedback_type == "positive":
            principle = self.principles["positive_feedback"]
            # Positive feedback amplifies response
            response = stimulus * principle["sensitivity"]
        else:
            response = stimulus
        
        return max(0.0, min(1.0, response))
    
    def apply_oscillatory_dynamics(self, 
                                 time_step: int,
                                 base_value: float) -> float:
        """
        Apply natural oscillatory behavior to system values.
        
        Args:
            time_step: Current simulation time step
            base_value: Base value to modulate
            
        Returns:
            Modulated value with oscillatory component
        """
        principle = self.principles["oscillatory_dynamics"]
        frequency = principle["base_frequency"]
        decay = principle["amplitude_decay"]
        
        # Calculate oscillation amplitude with decay
        amplitude = base_value * 0.1 * (decay ** time_step)
        
        # Apply sinusoidal oscillation
        oscillation = amplitude * math.sin(2 * math.pi * frequency * time_step)
        
        return base_value + oscillation
    
    def check_constraints(self, values: Dict[str, float]) -> Dict[str, bool]:
        """
        Check if system values are within defined constraints.
        
        Args:
            values: Dictionary of system values to check
            
        Returns:
            Dictionary indicating constraint violations
        """
        violations = {}
        
        for value_name, value in values.items():
            if value_name in self.constraints:
                constraint = self.constraints[value_name]
                
                if isinstance(constraint.get("min"), (int, float)) and \
                   isinstance(constraint.get("max"), (int, float)):
                    # Simple min/max constraint
                    violations[value_name] = not (constraint["min"] <= value <= constraint["max"])
                elif isinstance(constraint, dict) and "vasopressin" in constraint:
                    # Nested hormone constraints
                    violations[value_name] = {}
                    for hormone, limits in constraint.items():
                        if isinstance(limits, dict) and "min" in limits and "max" in limits:
                            hormone_value = values.get(hormone, 0)
                            violations[value_name][hormone] = not (
                                limits["min"] <= hormone_value <= limits["max"]
                            )
        
        return violations
    
    def get_principle_by_type(self, principle_type: PrincipleType) -> Dict[str, Dict[str, Any]]:
        """
        Retrieve all principles of a specific type.
        
        Args:
            principle_type: Type of principle to retrieve
            
        Returns:
            Dictionary of matching principles
        """
        matching_principles = {}
        
        for name, principle in self.principles.items():
            if principle["type"] == principle_type:
                matching_principles[name] = principle
        
        return matching_principles
    
    def calculate_system_stability(self, 
                                 activation_history: List[float],
                                 window_size: int = 10) -> float:
        """
        Calculate system stability based on recent activation history.
        
        Args:
            activation_history: List of recent activation values
            window_size: Number of recent values to consider
            
        Returns:
            Stability metric (0 = unstable, 1 = perfectly stable)
        """
        if len(activation_history) < window_size:
            return 0.5  # Insufficient data
        
        recent_values = activation_history[-window_size:]
        
        # Calculate variance as instability measure
        mean_value = sum(recent_values) / len(recent_values)
        variance = sum((x - mean_value) ** 2 for x in recent_values) / len(recent_values)
        
        # Convert variance to stability (inverse relationship)
        stability = 1 / (1 + variance * 10)
        
        return stability
    
    def get_emergency_protocols(self) -> Dict[str, Dict[str, Any]]:
        """
        Define emergency response protocols for critical system states.
        
        Returns:
            Dictionary of emergency protocols
        """
        return {
            "hormone_depletion": {
                "trigger": "hormone_concentration < depletion_threshold",
                "action": "emergency_synthesis_boost",
                "multiplier": 3.0,
                "duration": 20
            },
            "system_overload": {
                "trigger": "activation_level > emergency_threshold",
                "action": "safety_shutdown",
                "reduction_rate": 0.1,
                "duration": 10
            },
            "oscillation_instability": {
                "trigger": "stability < 0.3",
                "action": "damping_increase",
                "damping_factor": 0.8,
                "duration": 15
            }
        }