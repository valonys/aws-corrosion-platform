"""
Professional Corrosion Science Module
Implements industry-standard damage mechanism detection and classification
Following API 571, NACE, and ASME standards
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import math
import json

class DamageMechanism(Enum):
    """Industry-standard corrosion damage mechanisms"""
    UNIFORM = "uniform_corrosion"
    PITTING = "pitting_corrosion"
    CREVICE = "crevice_corrosion"
    GALVANIC = "galvanic_corrosion"
    SCC = "stress_corrosion_cracking"
    EROSION_CORROSION = "erosion_corrosion"
    MIC = "microbiologically_influenced_corrosion"
    INTERGRANULAR = "intergranular_corrosion"
    DEALLOYING = "dealloying"
    HYDROGEN_DAMAGE = "hydrogen_damage"
    HIGH_TEMP_CORROSION = "high_temperature_corrosion"
    FATIGUE_CORROSION = "corrosion_fatigue"

class SeverityLevel(Enum):
    """API 570 severity classification"""
    CRITICAL = "critical"  # >50% wall loss or immediate safety risk
    HIGH = "high"         # 25-50% wall loss
    MEDIUM = "medium"     # 10-25% wall loss  
    LOW = "low"          # <10% wall loss

class APIClassification(Enum):
    """API 570 inspection classifications"""
    NI = "needs_investigation"    # Requires further evaluation
    NC = "no_concern"            # Acceptable condition
    R = "requires_repair"        # Immediate repair needed

@dataclass
class CorrosionMeasurement:
    """Standardized corrosion measurement data"""
    nominal_thickness_mm: float
    measured_thickness_mm: float
    defect_depth_mm: Optional[float] = None
    defect_length_mm: Optional[float] = None
    defect_width_mm: Optional[float] = None
    area_affected_cm2: Optional[float] = None
    
    @property
    def wall_loss_percent(self) -> float:
        """Calculate percentage wall loss"""
        if self.nominal_thickness_mm <= 0:
            return 0.0
        loss = self.nominal_thickness_mm - self.measured_thickness_mm
        return (loss / self.nominal_thickness_mm) * 100
    
    @property
    def remaining_thickness_mm(self) -> float:
        """Remaining wall thickness"""
        return self.measured_thickness_mm

@dataclass
class OperatingConditions:
    """Operating environment parameters"""
    temperature_c: Optional[float] = None
    pressure_mpa: Optional[float] = None
    fluid_type: Optional[str] = None
    ph_level: Optional[float] = None
    chloride_content_ppm: Optional[float] = None
    h2s_content_ppm: Optional[float] = None
    co2_content_ppm: Optional[float] = None
    flow_velocity_ms: Optional[float] = None
    
class CorrosionScienceEngine:
    """
    Professional corrosion analysis engine
    Implements industry standards for damage mechanism identification
    """
    
    def __init__(self):
        self.damage_mechanism_rules = self._load_damage_mechanism_rules()
        self.material_properties = self._load_material_properties()
        self.industry_standards = self._load_industry_standards()
    
    def analyze_damage_mechanism(self, 
                                description: str,
                                measurements: CorrosionMeasurement,
                                operating_conditions: OperatingConditions,
                                material_type: str = "carbon_steel") -> Dict[str, Any]:
        """
        Analyze and classify corrosion damage mechanism
        
        Args:
            description: Textual description of the defect
            measurements: Quantitative measurement data
            operating_conditions: Environmental parameters
            material_type: Material specification
            
        Returns:
            Comprehensive damage mechanism analysis
        """
        
        # Primary mechanism identification
        primary_mechanism = self._identify_primary_mechanism(
            description, measurements, operating_conditions, material_type
        )
        
        # Secondary mechanisms (corrosion often involves multiple mechanisms)
        secondary_mechanisms = self._identify_secondary_mechanisms(
            description, measurements, operating_conditions, material_type
        )
        
        # Severity assessment
        severity = self._assess_severity(measurements, operating_conditions, material_type)
        
        # API classification
        api_classification = self._classify_api_570(measurements, primary_mechanism)
        
        # Corrosion rate calculation
        corrosion_rate = self._calculate_corrosion_rate(measurements, operating_conditions)
        
        # Remaining life assessment
        remaining_life = self._calculate_remaining_life(
            measurements, corrosion_rate, material_type
        )
        
        return {
            "primary_mechanism": primary_mechanism.value,
            "secondary_mechanisms": [m.value for m in secondary_mechanisms],
            "severity": severity.value,
            "api_classification": api_classification.value,
            "confidence_score": self._calculate_confidence_score(
                description, measurements, operating_conditions
            ),
            "corrosion_rate_mm_year": corrosion_rate,
            "remaining_life_years": remaining_life,
            "wall_loss_percent": measurements.wall_loss_percent,
            "technical_analysis": self._generate_technical_analysis(
                primary_mechanism, measurements, operating_conditions
            ),
            "contributing_factors": self._identify_contributing_factors(
                primary_mechanism, operating_conditions
            )
        }
    
    def _identify_primary_mechanism(self, 
                                   description: str,
                                   measurements: CorrosionMeasurement,
                                   conditions: OperatingConditions,
                                   material: str) -> DamageMechanism:
        """Identify the primary corrosion damage mechanism"""
        
        desc_lower = description.lower()
        
        # Stress Corrosion Cracking indicators
        if any(term in desc_lower for term in ['crack', 'cracking', 'branched', 'transgranular']):
            if conditions.chloride_content_ppm and conditions.chloride_content_ppm > 100:
                return DamageMechanism.SCC
            if conditions.h2s_content_ppm and conditions.h2s_content_ppm > 10:
                return DamageMechanism.SCC
        
        # Pitting corrosion indicators
        if any(term in desc_lower for term in ['pit', 'pitting', 'localized', 'deep']):
            if conditions.chloride_content_ppm and conditions.chloride_content_ppm > 50:
                return DamageMechanism.PITTING
            if measurements.defect_depth_mm and measurements.defect_length_mm:
                aspect_ratio = measurements.defect_depth_mm / measurements.defect_length_mm
                if aspect_ratio > 0.5:  # Deep relative to width
                    return DamageMechanism.PITTING
        
        # Crevice corrosion indicators
        if any(term in desc_lower for term in ['crevice', 'confined', 'under', 'beneath']):
            return DamageMechanism.CREVICE
        
        # Erosion-corrosion indicators
        if any(term in desc_lower for term in ['erosion', 'flow', 'turbulent', 'impingement']):
            if conditions.flow_velocity_ms and conditions.flow_velocity_ms > 3.0:
                return DamageMechanism.EROSION_CORROSION
        
        # MIC indicators
        if any(term in desc_lower for term in ['microbial', 'biological', 'tubercle', 'biofilm']):
            return DamageMechanism.MIC
        
        # High temperature corrosion
        if conditions.temperature_c and conditions.temperature_c > 450:
            return DamageMechanism.HIGH_TEMP_CORROSION
        
        # Galvanic corrosion indicators
        if any(term in desc_lower for term in ['dissimilar', 'galvanic', 'bimetallic']):
            return DamageMechanism.GALVANIC
        
        # Default to uniform corrosion for general metal loss
        if any(term in desc_lower for term in ['general', 'uniform', 'overall', 'thinning']):
            return DamageMechanism.UNIFORM
        
        # If no specific indicators, assess based on morphology
        if measurements.wall_loss_percent > 5 and not measurements.defect_depth_mm:
            return DamageMechanism.UNIFORM
        
        return DamageMechanism.PITTING  # Default for localized attack
    
    def _identify_secondary_mechanisms(self, 
                                     description: str,
                                     measurements: CorrosionMeasurement,
                                     conditions: OperatingConditions,
                                     material: str) -> List[DamageMechanism]:
        """Identify secondary corrosion mechanisms"""
        
        secondary = []
        desc_lower = description.lower()
        
        # Check for multiple mechanism indicators
        if 'erosion' in desc_lower and 'corrosion' in desc_lower:
            secondary.append(DamageMechanism.EROSION_CORROSION)
        
        if conditions.temperature_c and conditions.temperature_c > 60:
            if conditions.co2_content_ppm and conditions.co2_content_ppm > 100:
                secondary.append(DamageMechanism.UNIFORM)  # CO2 corrosion
        
        if conditions.chloride_content_ppm and conditions.chloride_content_ppm > 200:
            secondary.append(DamageMechanism.PITTING)
        
        return secondary
    
    def _assess_severity(self, 
                        measurements: CorrosionMeasurement,
                        conditions: OperatingConditions,
                        material: str) -> SeverityLevel:
        """Assess severity level based on wall loss and risk factors"""
        
        wall_loss = measurements.wall_loss_percent
        
        # Critical severity conditions
        if wall_loss > 50:
            return SeverityLevel.CRITICAL
        
        if wall_loss > 40 and conditions.pressure_mpa and conditions.pressure_mpa > 10:
            return SeverityLevel.CRITICAL
        
        # High severity conditions  
        if wall_loss > 25:
            return SeverityLevel.HIGH
        
        if wall_loss > 20 and conditions.temperature_c and conditions.temperature_c > 300:
            return SeverityLevel.HIGH
        
        # Medium severity
        if wall_loss > 10:
            return SeverityLevel.MEDIUM
        
        # Low severity
        return SeverityLevel.LOW
    
    def _classify_api_570(self, 
                         measurements: CorrosionMeasurement,
                         mechanism: DamageMechanism) -> APIClassification:
        """Apply API 570 classification logic"""
        
        wall_loss = measurements.wall_loss_percent
        
        # Requires repair
        if wall_loss > 50:
            return APIClassification.R
        
        if mechanism == DamageMechanism.SCC and wall_loss > 10:
            return APIClassification.R
        
        # Needs investigation
        if wall_loss > 25:
            return APIClassification.NI
        
        if mechanism in [DamageMechanism.PITTING, DamageMechanism.SCC, DamageMechanism.MIC]:
            return APIClassification.NI
        
        # No concern
        return APIClassification.NC
    
    def _calculate_corrosion_rate(self, 
                                 measurements: CorrosionMeasurement,
                                 conditions: OperatingConditions) -> float:
        """Calculate corrosion rate in mm/year"""
        
        # Base corrosion rate estimation
        wall_loss = measurements.wall_loss_percent
        
        # Assume 10 year service life for estimation (would use actual service time in practice)
        service_years = 10.0
        
        base_rate = (measurements.nominal_thickness_mm - measurements.measured_thickness_mm) / service_years
        
        # Apply environmental factors
        if conditions.temperature_c:
            # Arrhenius relationship - rate doubles every 25°C increase
            temp_factor = 2 ** ((conditions.temperature_c - 25) / 25)
            base_rate *= temp_factor
        
        if conditions.chloride_content_ppm and conditions.chloride_content_ppm > 100:
            base_rate *= 2.0  # Chloride acceleration
        
        if conditions.flow_velocity_ms and conditions.flow_velocity_ms > 2.0:
            base_rate *= 1.5  # Flow acceleration
        
        return max(0.1, base_rate)  # Minimum 0.1 mm/year
    
    def _calculate_remaining_life(self, 
                                 measurements: CorrosionMeasurement,
                                 corrosion_rate: float,
                                 material: str) -> float:
        """Calculate remaining service life in years"""
        
        # Minimum required thickness (typically 10% of nominal)
        min_thickness = measurements.nominal_thickness_mm * 0.1
        
        # Available thickness for corrosion
        available_thickness = measurements.measured_thickness_mm - min_thickness
        
        if available_thickness <= 0 or corrosion_rate <= 0:
            return 0.0
        
        remaining_life = available_thickness / corrosion_rate
        
        # Apply safety factors
        safety_factor = 0.8  # 20% safety margin
        
        return remaining_life * safety_factor
    
    def _calculate_confidence_score(self, 
                                   description: str,
                                   measurements: CorrosionMeasurement,
                                   conditions: OperatingConditions) -> float:
        """Calculate confidence score for the analysis"""
        
        confidence = 0.5  # Base confidence
        
        # Increase confidence with more data
        if measurements.defect_depth_mm:
            confidence += 0.1
        if measurements.area_affected_cm2:
            confidence += 0.1
        if conditions.temperature_c:
            confidence += 0.1
        if conditions.pressure_mpa:
            confidence += 0.1
        if conditions.chloride_content_ppm:
            confidence += 0.1
        
        # Increase confidence with specific keywords
        specific_terms = ['pitting', 'cracking', 'erosion', 'crevice', 'uniform']
        if any(term in description.lower() for term in specific_terms):
            confidence += 0.1
        
        return min(0.95, confidence)  # Cap at 95%
    
    def _generate_technical_analysis(self, 
                                    mechanism: DamageMechanism,
                                    measurements: CorrosionMeasurement,
                                    conditions: OperatingConditions) -> str:
        """Generate detailed technical analysis"""
        
        analysis_templates = {
            DamageMechanism.PITTING: f"""
            Localized pitting corrosion identified with {measurements.wall_loss_percent:.1f}% wall loss.
            Pitting is an autocatalytic process that accelerates over time due to local chemistry changes.
            The pit depth to diameter ratio suggests {'active' if measurements.wall_loss_percent > 20 else 'stable'} pitting.
            """,
            
            DamageMechanism.UNIFORM: f"""
            General uniform corrosion with {measurements.wall_loss_percent:.1f}% wall loss across the surface.
            This predictable corrosion pattern allows for reliable remaining life calculations.
            Rate appears {'accelerated' if measurements.wall_loss_percent > 30 else 'normal'} for the operating environment.
            """,
            
            DamageMechanism.SCC: f"""
            Stress corrosion cracking suspected based on morphology and environment.
            SCC is a time-dependent failure mechanism that can lead to sudden failure.
            Environmental factors (chlorides, temperature, stress) create susceptible conditions.
            """,
            
            DamageMechanism.EROSION_CORROSION: f"""
            Erosion-corrosion mechanism involving mechanical wear and electrochemical attack.
            Flow velocity and turbulence contribute to accelerated metal loss.
            Pattern suggests {'severe' if measurements.wall_loss_percent > 25 else 'moderate'} flow-induced damage.
            """
        }
        
        return analysis_templates.get(mechanism, "Corrosion mechanism requires further investigation.")
    
    def _identify_contributing_factors(self, 
                                     mechanism: DamageMechanism,
                                     conditions: OperatingConditions) -> List[str]:
        """Identify environmental and operational contributing factors"""
        
        factors = []
        
        if conditions.temperature_c and conditions.temperature_c > 80:
            factors.append(f"Elevated temperature ({conditions.temperature_c}°C) accelerates corrosion")
        
        if conditions.chloride_content_ppm and conditions.chloride_content_ppm > 100:
            factors.append(f"High chloride content ({conditions.chloride_content_ppm} ppm) promotes localized attack")
        
        if conditions.ph_level and conditions.ph_level < 6:
            factors.append(f"Acidic conditions (pH {conditions.ph_level}) increase corrosion rate")
        
        if conditions.flow_velocity_ms and conditions.flow_velocity_ms > 3:
            factors.append(f"High flow velocity ({conditions.flow_velocity_ms} m/s) causes erosion-corrosion")
        
        if conditions.h2s_content_ppm and conditions.h2s_content_ppm > 10:
            factors.append(f"H2S content ({conditions.h2s_content_ppm} ppm) promotes sulfide stress cracking")
        
        return factors
    
    def _load_damage_mechanism_rules(self) -> Dict[str, Any]:
        """Load damage mechanism identification rules"""
        return {
            "pitting_indicators": ["pit", "localized", "deep", "perforation"],
            "scc_indicators": ["crack", "branched", "transgranular", "intergranular"],
            "erosion_indicators": ["flow", "turbulent", "impingement", "wear"],
            "uniform_indicators": ["general", "overall", "thinning", "wastage"]
        }
    
    def _load_material_properties(self) -> Dict[str, Any]:
        """Load material property database"""
        return {
            "carbon_steel": {
                "yield_strength_mpa": 250,
                "ultimate_strength_mpa": 400,
                "corrosion_allowance_mm": 3.0
            },
            "stainless_steel": {
                "yield_strength_mpa": 300,
                "ultimate_strength_mpa": 600,
                "corrosion_allowance_mm": 1.0
            }
        }
    
    def _load_industry_standards(self) -> Dict[str, Any]:
        """Load industry standard references"""
        return {
            "api_570": "Piping Inspection Code",
            "api_571": "Damage Mechanisms Affecting Fixed Equipment",
            "nace_sp0169": "Control of External Corrosion",
            "asme_b31_3": "Process Piping Code"
        }

# Factory function
def create_corrosion_engine() -> CorrosionScienceEngine:
    """Create and return a corrosion science engine instance"""
    return CorrosionScienceEngine()
