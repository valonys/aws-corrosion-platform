"""
SageMaker Predictor for Corrosion Forecasting
Optional component for advanced corrosion rate prediction and remaining life estimation
"""

import os
import json
import boto3
import numpy as np
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

class CorrosionPredictor:
    """
    SageMaker endpoint wrapper for corrosion forecasting
    This is a placeholder implementation for when a trained model is available
    """
    
    def __init__(self, endpoint_name: Optional[str] = None):
        self.endpoint_name = endpoint_name or os.getenv("SAGEMAKER_ENDPOINT_NAME")
        self.sagemaker_runtime = boto3.client("sagemaker-runtime") if self.endpoint_name else None
        
    def predict_corrosion_rate(self, 
                             wall_thickness_history: List[float],
                             timestamps: List[str],
                             environmental_factors: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        Predict corrosion rate based on historical wall thickness measurements
        
        Args:
            wall_thickness_history: List of wall thickness measurements (mm)
            timestamps: Corresponding timestamps for measurements
            environmental_factors: Optional environmental data (temperature, humidity, etc.)
            
        Returns:
            Dictionary with predicted corrosion rate and remaining life
        """
        
        if not self.sagemaker_runtime or not self.endpoint_name:
            # Fallback to simple linear regression if SageMaker is not available
            return self._simple_corrosion_prediction(wall_thickness_history, timestamps)
        
        try:
            # Prepare input data for SageMaker model
            input_data = {
                "wall_thickness_history": wall_thickness_history,
                "timestamps": timestamps,
                "environmental_factors": environmental_factors or {}
            }
            
            # Invoke SageMaker endpoint
            response = self.sagemaker_runtime.invoke_endpoint(
                EndpointName=self.endpoint_name,
                ContentType="application/json",
                Body=json.dumps(input_data)
            )
            
            # Parse response
            result = json.loads(response['Body'].read().decode())
            
            return {
                "corrosion_rate_mm_per_year": result.get("corrosion_rate", 0.0),
                "remaining_life_months": result.get("remaining_life_months", 0),
                "confidence_interval": result.get("confidence_interval", [0.0, 0.0]),
                "prediction_model": "sagemaker",
                "model_version": result.get("model_version", "1.0")
            }
            
        except Exception as e:
            print(f"SageMaker prediction failed: {str(e)}")
            # Fallback to simple prediction
            return self._simple_corrosion_prediction(wall_thickness_history, timestamps)
    
    def _simple_corrosion_prediction(self, 
                                   wall_thickness_history: List[float], 
                                   timestamps: List[str]) -> Dict[str, Any]:
        """
        Simple linear regression fallback for corrosion rate prediction
        """
        
        if len(wall_thickness_history) < 2:
            return {
                "corrosion_rate_mm_per_year": 0.1,  # Default assumption
                "remaining_life_months": 120,  # 10 years default
                "confidence_interval": [0.05, 0.2],
                "prediction_model": "linear_fallback",
                "model_version": "1.0"
            }
        
        try:
            # Convert timestamps to days since first measurement
            first_date = datetime.fromisoformat(timestamps[0].replace('Z', '+00:00'))
            days = []
            for ts in timestamps:
                date = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                days.append((date - first_date).days)
            
            # Simple linear regression
            days = np.array(days)
            thickness = np.array(wall_thickness_history)
            
            # Calculate slope (corrosion rate in mm/day)
            if len(days) > 1 and days[-1] != days[0]:
                slope = (thickness[-1] - thickness[0]) / (days[-1] - days[0])
                corrosion_rate_per_year = -slope * 365  # Convert to mm/year (positive value)
            else:
                corrosion_rate_per_year = 0.1  # Default
            
            # Estimate remaining life
            current_thickness = thickness[-1]
            minimum_thickness = current_thickness * 0.5  # Assume 50% is minimum safe thickness
            
            if corrosion_rate_per_year > 0:
                remaining_life_years = (current_thickness - minimum_thickness) / corrosion_rate_per_year
                remaining_life_months = max(0, remaining_life_years * 12)
            else:
                remaining_life_months = 120  # Default 10 years if no degradation
            
            return {
                "corrosion_rate_mm_per_year": max(0.0, corrosion_rate_per_year),
                "remaining_life_months": int(remaining_life_months),
                "confidence_interval": [
                    max(0.0, corrosion_rate_per_year * 0.5),
                    corrosion_rate_per_year * 1.5
                ],
                "prediction_model": "linear_fallback",
                "model_version": "1.0",
                "data_points": len(wall_thickness_history)
            }
            
        except Exception as e:
            print(f"Simple prediction failed: {str(e)}")
            return {
                "corrosion_rate_mm_per_year": 0.1,
                "remaining_life_months": 120,
                "confidence_interval": [0.05, 0.2],
                "prediction_model": "default",
                "model_version": "1.0",
                "error": str(e)
            }
    
    def predict_failure_probability(self, 
                                  current_thickness: float,
                                  nominal_thickness: float,
                                  corrosion_rate: float,
                                  operating_pressure: Optional[float] = None) -> Dict[str, Any]:
        """
        Predict probability of failure based on current condition
        
        Args:
            current_thickness: Current wall thickness (mm)
            nominal_thickness: Original/nominal thickness (mm)
            corrosion_rate: Corrosion rate (mm/year)
            operating_pressure: Operating pressure (bar)
            
        Returns:
            Failure probability analysis
        """
        
        # Calculate wall loss percentage
        wall_loss_percent = ((nominal_thickness - current_thickness) / nominal_thickness) * 100
        
        # Simple failure probability model
        if wall_loss_percent > 50:
            failure_probability = 0.8  # High risk
        elif wall_loss_percent > 30:
            failure_probability = 0.4  # Medium risk
        elif wall_loss_percent > 10:
            failure_probability = 0.1  # Low risk
        else:
            failure_probability = 0.02  # Very low risk
        
        # Adjust based on corrosion rate
        if corrosion_rate > 1.0:  # High corrosion rate
            failure_probability *= 1.5
        elif corrosion_rate > 0.5:  # Medium corrosion rate
            failure_probability *= 1.2
        
        # Cap at 95%
        failure_probability = min(0.95, failure_probability)
        
        # Risk categories
        if failure_probability > 0.7:
            risk_category = "CRITICAL"
        elif failure_probability > 0.3:
            risk_category = "HIGH"
        elif failure_probability > 0.1:
            risk_category = "MEDIUM"
        else:
            risk_category = "LOW"
        
        return {
            "failure_probability": failure_probability,
            "risk_category": risk_category,
            "wall_loss_percent": wall_loss_percent,
            "contributing_factors": {
                "wall_loss": wall_loss_percent > 30,
                "high_corrosion_rate": corrosion_rate > 0.5,
                "pressure_factor": operating_pressure is not None and operating_pressure > 10
            },
            "recommendation": self._get_risk_recommendation(risk_category)
        }
    
    def _get_risk_recommendation(self, risk_category: str) -> str:
        """Get recommendation based on risk category"""
        recommendations = {
            "CRITICAL": "Immediate shutdown and emergency repair required",
            "HIGH": "Schedule repair within 30 days, increase monitoring frequency",
            "MEDIUM": "Plan maintenance within 6 months, quarterly inspections",
            "LOW": "Continue normal operation, annual inspections"
        }
        return recommendations.get(risk_category, "Assess condition and determine appropriate action")

# Factory function
def create_predictor(endpoint_name: Optional[str] = None) -> CorrosionPredictor:
    """Create a corrosion predictor instance"""
    return CorrosionPredictor(endpoint_name)

# Example usage
if __name__ == "__main__":
    # Demo usage
    predictor = create_predictor()
    
    # Example historical data
    wall_thickness_history = [12.0, 11.8, 11.5, 11.2, 10.9]  # mm
    timestamps = [
        "2023-01-01T00:00:00Z",
        "2023-04-01T00:00:00Z", 
        "2023-07-01T00:00:00Z",
        "2023-10-01T00:00:00Z",
        "2024-01-01T00:00:00Z"
    ]
    
    # Predict corrosion rate
    prediction = predictor.predict_corrosion_rate(wall_thickness_history, timestamps)
    print(f"Corrosion prediction: {json.dumps(prediction, indent=2)}")
    
    # Predict failure probability
    failure_analysis = predictor.predict_failure_probability(
        current_thickness=10.9,
        nominal_thickness=12.0,
        corrosion_rate=prediction["corrosion_rate_mm_per_year"]
    )
    print(f"Failure analysis: {json.dumps(failure_analysis, indent=2)}")
