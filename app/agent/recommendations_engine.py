"""
Professional Recommendations Engine
Generates industry-standard repair and maintenance recommendations
Following API 570, NACE, and ASME guidelines
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime, timedelta

from .corrosion_science import DamageMechanism, SeverityLevel, APIClassification, CorrosionMeasurement

class RepairMethod(Enum):
    """Industry-standard repair methods"""
    IMMEDIATE_SHUTDOWN = "immediate_shutdown"
    WELD_REPAIR = "weld_repair"
    COMPOSITE_WRAP = "composite_wrap"
    CLAMP_INSTALLATION = "clamp_installation"
    SLEEVE_INSTALLATION = "sleeve_installation"
    COATING_APPLICATION = "coating_application"
    CATHODIC_PROTECTION = "cathodic_protection"
    CHEMICAL_TREATMENT = "chemical_treatment"
    REPLACEMENT = "component_replacement"
    MONITORING = "enhanced_monitoring"
    NO_ACTION = "no_action_required"

class InspectionMethod(Enum):
    """Inspection techniques"""
    VISUAL = "visual_inspection"
    UT = "ultrasonic_testing"
    RT = "radiographic_testing"
    MT = "magnetic_particle_testing"
    PT = "penetrant_testing"
    EDDY_CURRENT = "eddy_current_testing"
    GUIDED_WAVE = "guided_wave_testing"
    SMART_PIG = "intelligent_pigging"

class Priority(Enum):
    """Maintenance priority levels"""
    IMMEDIATE = "immediate"      # 0-7 days
    URGENT = "urgent"           # 1-30 days
    SCHEDULED = "scheduled"     # Next turnaround
    ROUTINE = "routine"         # Normal schedule

@dataclass
class RepairRecommendation:
    """Structured repair recommendation"""
    method: RepairMethod
    priority: Priority
    estimated_cost_usd: Optional[float]
    estimated_duration_hours: Optional[float]
    required_skills: List[str]
    safety_requirements: List[str]
    materials_needed: List[str]
    procedure_reference: Optional[str]
    
@dataclass
class InspectionRecommendation:
    """Structured inspection recommendation"""
    method: InspectionMethod
    frequency_months: int
    next_inspection_date: datetime
    acceptance_criteria: str
    procedure_reference: str

class RecommendationsEngine:
    """
    Professional recommendations engine for corrosion management
    Generates industry-compliant repair and maintenance guidance
    """
    
    def __init__(self):
        self.repair_database = self._load_repair_database()
        self.cost_database = self._load_cost_database()
        self.procedure_references = self._load_procedure_references()
        self.safety_requirements = self._load_safety_requirements()
    
    def generate_recommendations(self,
                               damage_mechanism: DamageMechanism,
                               severity: SeverityLevel,
                               api_classification: APIClassification,
                               measurements: CorrosionMeasurement,
                               component_type: str = "piping",
                               operating_pressure_mpa: float = 1.0,
                               material_type: str = "carbon_steel") -> Dict[str, Any]:
        """
        Generate comprehensive repair and maintenance recommendations
        
        Args:
            damage_mechanism: Primary corrosion mechanism
            severity: Severity level assessment
            api_classification: API 570 classification
            measurements: Corrosion measurement data
            component_type: Type of equipment (piping, vessel, etc.)
            operating_pressure_mpa: Operating pressure
            material_type: Material specification
            
        Returns:
            Comprehensive recommendations package
        """
        
        # Primary repair recommendation
        repair_rec = self._generate_repair_recommendation(
            damage_mechanism, severity, api_classification, measurements,
            component_type, operating_pressure_mpa, material_type
        )
        
        # Inspection recommendations
        inspection_rec = self._generate_inspection_recommendation(
            damage_mechanism, severity, measurements, component_type
        )
        
        # Preventive measures
        prevention_measures = self._generate_prevention_measures(
            damage_mechanism, component_type, material_type
        )
        
        # Risk mitigation strategies
        risk_mitigation = self._generate_risk_mitigation(
            damage_mechanism, severity, operating_pressure_mpa
        )
        
        # Cost-benefit analysis
        cost_analysis = self._generate_cost_analysis(
            repair_rec, measurements, component_type
        )
        
        # Regulatory compliance
        compliance_requirements = self._generate_compliance_requirements(
            damage_mechanism, severity, component_type
        )
        
        return {
            "repair_recommendation": repair_rec,
            "inspection_recommendation": inspection_rec,
            "prevention_measures": prevention_measures,
            "risk_mitigation": risk_mitigation,
            "cost_analysis": cost_analysis,
            "compliance_requirements": compliance_requirements,
            "generated_timestamp": datetime.now().isoformat(),
            "standards_applied": ["API 570", "API 571", "NACE SP0169", "ASME B31.3"]
        }
    
    def _generate_repair_recommendation(self,
                                      mechanism: DamageMechanism,
                                      severity: SeverityLevel,
                                      classification: APIClassification,
                                      measurements: CorrosionMeasurement,
                                      component_type: str,
                                      pressure: float,
                                      material: str) -> Dict[str, Any]:
        """Generate specific repair recommendations"""
        
        # Critical severity - immediate action required
        if severity == SeverityLevel.CRITICAL or classification == APIClassification.R:
            if measurements.wall_loss_percent > 70:
                return self._create_repair_recommendation(
                    RepairMethod.IMMEDIATE_SHUTDOWN,
                    Priority.IMMEDIATE,
                    "Critical wall loss requires immediate shutdown and replacement",
                    cost_multiplier=3.0
                )
            elif mechanism == DamageMechanism.SCC:
                return self._create_repair_recommendation(
                    RepairMethod.IMMEDIATE_SHUTDOWN,
                    Priority.IMMEDIATE,
                    "Stress corrosion cracking poses immediate failure risk",
                    cost_multiplier=2.5
                )
            else:
                return self._create_repair_recommendation(
                    RepairMethod.WELD_REPAIR,
                    Priority.IMMEDIATE,
                    "Immediate weld repair required to restore structural integrity"
                )
        
        # High severity recommendations
        elif severity == SeverityLevel.HIGH:
            if mechanism == DamageMechanism.PITTING:
                return self._create_repair_recommendation(
                    RepairMethod.COMPOSITE_WRAP,
                    Priority.URGENT,
                    "Composite wrap repair suitable for localized pitting corrosion"
                )
            elif mechanism == DamageMechanism.EROSION_CORROSION:
                return self._create_repair_recommendation(
                    RepairMethod.SLEEVE_INSTALLATION,
                    Priority.URGENT,
                    "Sleeve installation to protect against continued erosion"
                )
            else:
                return self._create_repair_recommendation(
                    RepairMethod.WELD_REPAIR,
                    Priority.URGENT,
                    "Weld repair recommended within 30 days"
                )
        
        # Medium severity recommendations
        elif severity == SeverityLevel.MEDIUM:
            if mechanism == DamageMechanism.UNIFORM:
                return self._create_repair_recommendation(
                    RepairMethod.COATING_APPLICATION,
                    Priority.SCHEDULED,
                    "Protective coating application during next turnaround"
                )
            elif mechanism == DamageMechanism.GALVANIC:
                return self._create_repair_recommendation(
                    RepairMethod.CATHODIC_PROTECTION,
                    Priority.SCHEDULED,
                    "Cathodic protection system to mitigate galvanic corrosion"
                )
            else:
                return self._create_repair_recommendation(
                    RepairMethod.CLAMP_INSTALLATION,
                    Priority.SCHEDULED,
                    "Temporary clamp repair until permanent solution"
                )
        
        # Low severity recommendations
        else:
            return self._create_repair_recommendation(
                RepairMethod.MONITORING,
                Priority.ROUTINE,
                "Enhanced monitoring with trending analysis"
            )
    
    def _create_repair_recommendation(self,
                                    method: RepairMethod,
                                    priority: Priority,
                                    rationale: str,
                                    cost_multiplier: float = 1.0) -> Dict[str, Any]:
        """Create structured repair recommendation"""
        
        base_costs = {
            RepairMethod.IMMEDIATE_SHUTDOWN: 50000,
            RepairMethod.WELD_REPAIR: 5000,
            RepairMethod.COMPOSITE_WRAP: 2000,
            RepairMethod.CLAMP_INSTALLATION: 1000,
            RepairMethod.SLEEVE_INSTALLATION: 8000,
            RepairMethod.COATING_APPLICATION: 3000,
            RepairMethod.CATHODIC_PROTECTION: 15000,
            RepairMethod.REPLACEMENT: 25000,
            RepairMethod.MONITORING: 500
        }
        
        estimated_cost = base_costs.get(method, 1000) * cost_multiplier
        
        return {
            "method": method.value,
            "priority": priority.value,
            "rationale": rationale,
            "estimated_cost_usd": estimated_cost,
            "estimated_duration_hours": self._get_repair_duration(method),
            "required_skills": self._get_required_skills(method),
            "safety_requirements": self._get_safety_requirements(method),
            "materials_needed": self._get_materials_needed(method),
            "procedure_reference": self._get_procedure_reference(method)
        }
    
    def _generate_inspection_recommendation(self,
                                          mechanism: DamageMechanism,
                                          severity: SeverityLevel,
                                          measurements: CorrosionMeasurement,
                                          component_type: str) -> Dict[str, Any]:
        """Generate inspection methodology and frequency recommendations"""
        
        # Select appropriate inspection method
        if mechanism == DamageMechanism.SCC:
            method = InspectionMethod.MT  # Magnetic particle for crack detection
            frequency = 6 if severity == SeverityLevel.CRITICAL else 12
        elif mechanism == DamageMechanism.PITTING:
            method = InspectionMethod.UT  # Ultrasonic for thickness measurement
            frequency = 12 if severity == SeverityLevel.HIGH else 24
        elif mechanism == DamageMechanism.UNIFORM:
            method = InspectionMethod.UT  # Ultrasonic thickness measurement
            frequency = 24 if severity == SeverityLevel.MEDIUM else 36
        elif mechanism == DamageMechanism.EROSION_CORROSION:
            method = InspectionMethod.GUIDED_WAVE  # Long-range inspection
            frequency = 18
        else:
            method = InspectionMethod.VISUAL  # General visual inspection
            frequency = 12
        
        # Adjust frequency based on severity
        if severity == SeverityLevel.CRITICAL:
            frequency = min(frequency, 6)
        elif severity == SeverityLevel.HIGH:
            frequency = min(frequency, 12)
        
        next_inspection = datetime.now() + timedelta(days=frequency * 30)
        
        return {
            "method": method.value,
            "frequency_months": frequency,
            "next_inspection_date": next_inspection.isoformat(),
            "acceptance_criteria": self._get_acceptance_criteria(mechanism, measurements),
            "procedure_reference": self._get_inspection_procedure(method),
            "inspector_qualifications": self._get_inspector_requirements(method)
        }
    
    def _generate_prevention_measures(self,
                                    mechanism: DamageMechanism,
                                    component_type: str,
                                    material_type: str) -> List[str]:
        """Generate preventive measures to mitigate future corrosion"""
        
        prevention_measures = []
        
        if mechanism == DamageMechanism.UNIFORM:
            prevention_measures.extend([
                "Apply protective coating system per NACE SP0169",
                "Implement cathodic protection where applicable",
                "Regular coating inspection and maintenance",
                "Environmental monitoring and control"
            ])
        
        elif mechanism == DamageMechanism.PITTING:
            prevention_measures.extend([
                "Reduce chloride content in process fluid",
                "Apply high-performance coating to susceptible areas",
                "Install corrosion inhibitor injection system",
                "Upgrade to corrosion-resistant alloy if economical"
            ])
        
        elif mechanism == DamageMechanism.SCC:
            prevention_measures.extend([
                "Stress relief heat treatment if feasible",
                "Remove or reduce environmental stressors (chlorides, H2S)",
                "Implement strict welding procedures per ASME B31.3",
                "Regular stress analysis and monitoring"
            ])
        
        elif mechanism == DamageMechanism.EROSION_CORROSION:
            prevention_measures.extend([
                "Flow velocity reduction through piping modifications",
                "Install erosion-resistant internal lining",
                "Upgrade to erosion-resistant materials",
                "Implement debris filtration systems"
            ])
        
        elif mechanism == DamageMechanism.MIC:
            prevention_measures.extend([
                "Implement biocide treatment program",
                "Improve drainage and eliminate stagnant areas",
                "Regular microbiological monitoring",
                "Upgrade materials to MIC-resistant alloys"
            ])
        
        # Common prevention measures
        prevention_measures.extend([
            "Establish corrosion monitoring program",
            "Train personnel on corrosion recognition",
            "Implement predictive maintenance strategies"
        ])
        
        return prevention_measures
    
    def _generate_risk_mitigation(self,
                                mechanism: DamageMechanism,
                                severity: SeverityLevel,
                                operating_pressure: float) -> Dict[str, Any]:
        """Generate risk mitigation strategies"""
        
        risk_level = "HIGH" if severity in [SeverityLevel.CRITICAL, SeverityLevel.HIGH] else "MEDIUM"
        
        mitigation_strategies = []
        
        if severity == SeverityLevel.CRITICAL:
            mitigation_strategies.extend([
                "Implement 24/7 monitoring of affected component",
                "Prepare emergency shutdown procedures",
                "Stage emergency repair materials on-site",
                "Conduct daily visual inspections"
            ])
        
        if mechanism == DamageMechanism.SCC:
            mitigation_strategies.extend([
                "Implement stress monitoring system",
                "Regular crack detection inspections",
                "Emergency response plan for sudden failure"
            ])
        
        if operating_pressure > 5.0:  # High pressure systems
            mitigation_strategies.extend([
                "Enhanced pressure testing protocols",
                "Redundant pressure relief systems",
                "Personnel exclusion zones during operation"
            ])
        
        return {
            "risk_level": risk_level,
            "mitigation_strategies": mitigation_strategies,
            "emergency_procedures": self._get_emergency_procedures(mechanism, severity),
            "personnel_safety": self._get_personnel_safety_measures(severity)
        }
    
    def _generate_cost_analysis(self,
                              repair_rec: Dict[str, Any],
                              measurements: CorrosionMeasurement,
                              component_type: str) -> Dict[str, Any]:
        """Generate cost-benefit analysis"""
        
        repair_cost = repair_rec.get("estimated_cost_usd", 0)
        
        # Calculate failure cost (consequence of no action)
        failure_cost = self._calculate_failure_cost(measurements, component_type)
        
        # Calculate ongoing monitoring costs
        monitoring_cost_annual = 2000  # Base monitoring cost
        
        # Calculate remaining life value
        remaining_life_years = max(1, 20 - (measurements.wall_loss_percent / 5))
        
        # ROI calculation
        avoided_cost = failure_cost - repair_cost
        roi_percent = (avoided_cost / repair_cost * 100) if repair_cost > 0 else 0
        
        return {
            "repair_cost_usd": repair_cost,
            "failure_cost_usd": failure_cost,
            "monitoring_cost_annual_usd": monitoring_cost_annual,
            "avoided_cost_usd": avoided_cost,
            "roi_percent": roi_percent,
            "payback_period_years": max(0.1, repair_cost / (failure_cost / remaining_life_years)),
            "recommendation": "REPAIR" if roi_percent > 50 else "MONITOR"
        }
    
    def _generate_compliance_requirements(self,
                                        mechanism: DamageMechanism,
                                        severity: SeverityLevel,
                                        component_type: str) -> Dict[str, Any]:
        """Generate regulatory compliance requirements"""
        
        requirements = []
        
        if severity == SeverityLevel.CRITICAL:
            requirements.extend([
                "Notify regulatory authority within 24 hours (if required)",
                "Document all findings per API 570 requirements",
                "Obtain engineering assessment for continued operation"
            ])
        
        if component_type == "pressure_vessel":
            requirements.extend([
                "Update vessel inspection records per ASME Section VIII",
                "Verify compliance with local pressure vessel regulations"
            ])
        
        if mechanism == DamageMechanism.SCC:
            requirements.extend([
                "Implement API 571 damage mechanism assessment",
                "Document environmental conditions per NACE standards"
            ])
        
        return {
            "applicable_standards": ["API 570", "API 571", "ASME B31.3", "NACE SP0169"],
            "regulatory_requirements": requirements,
            "documentation_needed": [
                "Inspection report with findings",
                "Repair procedure and qualification",
                "Post-repair inspection results",
                "Engineering assessment if required"
            ],
            "certification_required": severity == SeverityLevel.CRITICAL
        }
    
    # Helper methods for detailed recommendations
    def _get_repair_duration(self, method: RepairMethod) -> float:
        """Get estimated repair duration in hours"""
        durations = {
            RepairMethod.IMMEDIATE_SHUTDOWN: 24,
            RepairMethod.WELD_REPAIR: 8,
            RepairMethod.COMPOSITE_WRAP: 4,
            RepairMethod.CLAMP_INSTALLATION: 2,
            RepairMethod.SLEEVE_INSTALLATION: 12,
            RepairMethod.COATING_APPLICATION: 16,
            RepairMethod.CATHODIC_PROTECTION: 40,
            RepairMethod.REPLACEMENT: 32,
            RepairMethod.MONITORING: 1
        }
        return durations.get(method, 8)
    
    def _get_required_skills(self, method: RepairMethod) -> List[str]:
        """Get required skills for repair method"""
        skills_map = {
            RepairMethod.WELD_REPAIR: ["Certified welder", "NDT inspector", "Welding engineer"],
            RepairMethod.COMPOSITE_WRAP: ["Composite specialist", "Surface preparation technician"],
            RepairMethod.CLAMP_INSTALLATION: ["Mechanical fitter", "Torque specialist"],
            RepairMethod.COATING_APPLICATION: ["Coating applicator", "Surface preparation specialist"]
        }
        return skills_map.get(method, ["Qualified technician"])
    
    def _get_safety_requirements(self, method: RepairMethod) -> List[str]:
        """Get safety requirements for repair method"""
        return [
            "Hot work permit if welding required",
            "Confined space entry procedures if applicable",
            "Personal protective equipment per site standards",
            "Lock-out/Tag-out procedures",
            "Gas monitoring if required"
        ]
    
    def _get_materials_needed(self, method: RepairMethod) -> List[str]:
        """Get materials needed for repair method"""
        materials_map = {
            RepairMethod.WELD_REPAIR: ["Welding electrodes", "Backing material", "Grinding consumables"],
            RepairMethod.COMPOSITE_WRAP: ["Composite fabric", "Resin system", "Surface preparation materials"],
            RepairMethod.CLAMP_INSTALLATION: ["Repair clamp", "Gasket material", "Bolting hardware"]
        }
        return materials_map.get(method, ["Standard repair materials"])
    
    def _get_procedure_reference(self, method: RepairMethod) -> str:
        """Get procedure reference for repair method"""
        references = {
            RepairMethod.WELD_REPAIR: "ASME PCC-2 Article 401",
            RepairMethod.COMPOSITE_WRAP: "ASME PCC-2 Article 404",
            RepairMethod.CLAMP_INSTALLATION: "ASME PCC-2 Article 403"
        }
        return references.get(method, "Manufacturer's procedure")
    
    def _get_acceptance_criteria(self, mechanism: DamageMechanism, measurements: CorrosionMeasurement) -> str:
        """Get inspection acceptance criteria"""
        if mechanism == DamageMechanism.PITTING:
            return f"No pits deeper than {measurements.nominal_thickness_mm * 0.2:.1f}mm"
        elif mechanism == DamageMechanism.SCC:
            return "No crack-like indications detected"
        else:
            return f"Minimum thickness {measurements.nominal_thickness_mm * 0.8:.1f}mm"
    
    def _get_inspection_procedure(self, method: InspectionMethod) -> str:
        """Get inspection procedure reference"""
        procedures = {
            InspectionMethod.UT: "ASME Section V Article 4",
            InspectionMethod.MT: "ASME Section V Article 7",
            InspectionMethod.PT: "ASME Section V Article 6"
        }
        return procedures.get(method, "Standard inspection procedure")
    
    def _get_inspector_requirements(self, method: InspectionMethod) -> List[str]:
        """Get inspector qualification requirements"""
        return [
            "ASNT Level II certified in applicable method",
            "API 570 certification for piping inspection",
            "Company-specific qualification"
        ]
    
    def _calculate_failure_cost(self, measurements: CorrosionMeasurement, component_type: str) -> float:
        """Calculate estimated cost of failure"""
        base_costs = {
            "piping": 100000,
            "pressure_vessel": 500000,
            "storage_tank": 300000
        }
        
        base_cost = base_costs.get(component_type, 100000)
        
        # Increase cost based on severity
        severity_multiplier = 1 + (measurements.wall_loss_percent / 100)
        
        return base_cost * severity_multiplier
    
    def _get_emergency_procedures(self, mechanism: DamageMechanism, severity: SeverityLevel) -> List[str]:
        """Get emergency procedures for specific damage mechanisms"""
        procedures = ["Emergency shutdown procedure", "Personnel evacuation plan"]
        
        if mechanism == DamageMechanism.SCC:
            procedures.append("Crack monitoring and failure detection")
        
        if severity == SeverityLevel.CRITICAL:
            procedures.extend([
                "24-hour monitoring protocol",
                "Emergency repair team mobilization"
            ])
        
        return procedures
    
    def _get_personnel_safety_measures(self, severity: SeverityLevel) -> List[str]:
        """Get personnel safety measures"""
        measures = ["Standard PPE requirements", "Safety briefing for all personnel"]
        
        if severity == SeverityLevel.CRITICAL:
            measures.extend([
                "Restricted access to affected area",
                "Enhanced safety monitoring",
                "Emergency response team on standby"
            ])
        
        return measures
    
    def _load_repair_database(self) -> Dict[str, Any]:
        """Load repair method database"""
        return {"repair_methods": "loaded"}
    
    def _load_cost_database(self) -> Dict[str, Any]:
        """Load cost estimation database"""
        return {"cost_data": "loaded"}
    
    def _load_procedure_references(self) -> Dict[str, Any]:
        """Load procedure reference database"""
        return {"procedures": "loaded"}
    
    def _load_safety_requirements(self) -> Dict[str, Any]:
        """Load safety requirements database"""
        return {"safety_data": "loaded"}

# Factory function
def create_recommendations_engine() -> RecommendationsEngine:
    """Create and return a recommendations engine instance"""
    return RecommendationsEngine()
