"""
Found Energy Cost Curve Visualization - Streamlit Web App (Deployment Version)

A robust web application for displaying and analyzing Found Energy's 
Aluminum Fuel Technology cost curve projections.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
from scipy.interpolate import interp1d
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# App configuration
st.set_page_config(
    page_title="Found Energy Cost Curve",
    layout="wide",
    initial_sidebar_state="collapsed"
)

@dataclass
class CostCurveData:
    """Data class for cost curve information"""
    year: float
    cost_per_mwh: float
    label: str
    sub_label: str
    phase: str
    stage: str

@dataclass
class BenchmarkData:
    """Data class for benchmark information"""
    name: str
    cost_per_mwh: float
    category: str
    color: str

class DataLoader:
    """Handles loading and processing of cost curve data"""
    
    def __init__(self):
        # Hardcoded data for deployment
        self.cost_curve_data = [
            CostCurveData(2025, 250.0, "Phase 1 Stage 1", "Initial Development", "Phase 1", "Stage 1"),
            CostCurveData(2027, 180.0, "Phase 1 Stage 2", "Pilot Scale", "Phase 1", "Stage 2"),
            CostCurveData(2030, -180.0, "Phase 1 Stage 3", "Commercial Scale", "Phase 1", "Stage 3"),
            CostCurveData(2030, 290.0, "Phase 2 Stage 1", "Initial Development", "Phase 2", "Stage 1"),
            CostCurveData(2032, 150.0, "Phase 2 Stage 2", "Pilot Scale", "Phase 2", "Stage 2"),
            CostCurveData(2035, 50.0, "Phase 2 Stage 3", "Commercial Scale", "Phase 2", "Stage 3"),
        ]
        
        self.benchmark_data = [
            BenchmarkData("Natural Gas, Domestic Median", 25.0, "Fossil Fuels", "red"),
            BenchmarkData("Natural Gas, Domestic + $100 Carbon Penalty", 60.0, "Fossil Fuels", "red"),
            BenchmarkData("Natural Gas, International", 35.0, "Fossil Fuels", "red"),
            BenchmarkData("Coal, Domestic", 45.0, "Fossil Fuels", "red"),
            BenchmarkData("Coal, International", 55.0, "Fossil Fuels", "red"),
            BenchmarkData("Green Ammonia (excl. transport)", 120.0, "Competing E-Fuels", "blue"),
            BenchmarkData("Green Hydrogen (excl. transport)", 180.0, "Competing E-Fuels", "blue"),
        ]
    
    def load_cost_curve_data(self) -> List[CostCurveData]:
        """Return hardcoded cost curve data"""
        logger.info(f"Loaded {len(self.cost_curve_data)} cost curve data points")
        return self.cost_curve_data
    
    def load_benchmark_data(self) -> List[BenchmarkData]:
        """Return hardcoded benchmark data"""
        logger.info(f"Loaded {len(self.benchmark_data)} benchmark data points")
        return self.benchmark_data

class CostCurveAnalyzer:
    """Provides analysis and filtering capabilities for cost curve data"""
    
    def __init__(self, cost_data: List[CostCurveData], benchmark_data: List[BenchmarkData]):
        self.cost_data = cost_data
        self.benchmark_data = benchmark_data
    
    def get_phase_data(self, phase: str) -> List[CostCurveData]:
        """Get data for a specific phase"""
        return [data for data in self.cost_data if data.phase == phase]
    
    def get_benchmarks_by_category(self, category: str) -> List[BenchmarkData]:
        """Get benchmarks for a specific category"""
        return [benchmark for benchmark in self.benchmark_data if benchmark.category == category]

class AppState:
    """Manages Streamlit application state"""
    
    def __init__(self):
        if 'data_loaded' not in st.session_state:
            st.session_state.data_loaded = False
        if 'cost_data' not in st.session_state:
            st.session_state.cost_data = None
        if 'benchmark_data' not in st.session_state:
            st.session_state.benchmark_data = None

class CostCurveVisualizer:
    """Handles the creation and customization of Plotly visualizations"""
    
    def __init__(self, cost_data: List[CostCurveData], benchmark_data: List[BenchmarkData]):
        self.cost_data = cost_data
        self.benchmark_data = benchmark_data
        self.fig = None
    
    def create_visualization(self, curve_style: str = "smooth") -> go.Figure:
        """Create the main cost curve visualization"""
        self.fig = go.Figure()
        
        # Add phase curves and data points
        self._add_phase_curves(curve_style)
        
        # Add benchmark bands
        self._add_benchmark_bands()
        
        # Add benchmark lines
        self._add_benchmark_lines()
        
        # Add blended curve
        self._add_blended_curve()
        
        # Add phase curve labels
        self._add_phase_curve_labels()
        
        # Update layout
        self._update_layout()
        
        return self.fig
    
    def _add_phase_curves(self, curve_style: str):
        """Add phase curves and data points"""
        phases = ["Phase 1", "Phase 2"]
        colors = ["#708090", "#708090"]  # Slate gray for both
        
        for i, phase in enumerate(phases):
            phase_data = [data for data in self.cost_data if data.phase == phase]
            if not phase_data:
                continue
            
            # Sort by year
            phase_data.sort(key=lambda x: x.year)
            x_phase = [data.year for data in phase_data]
            y_phase = [data.cost_per_mwh for data in phase_data]
            
            # Create smooth curve
            x_smooth, y_smooth = self._create_smooth_curve(x_phase, y_phase, curve_style)
            
            # Add the curve line
            self.fig.add_trace(go.Scatter(
                x=x_smooth,
                y=y_smooth,
                mode='lines',
                name=f'{phase} Curve',
                line=dict(color=colors[i], width=3),
                showlegend=False
            ))
            
            # Add data point markers
            self.fig.add_trace(go.Scatter(
                x=x_phase,
                y=y_phase,
                mode='markers',
                name=f'{phase} Data Points',
                marker=dict(
                    size=12,
                    color=colors[i],
                    line=dict(width=2, color='white')
                ),
                showlegend=False
            ))
            
            # Add data point annotations
            self._add_data_point_annotations(phase_data)
    
    def _create_smooth_curve(self, x_data: List[float], y_data: List[float], curve_style: str) -> Tuple[List[float], List[float]]:
        """Create smooth curves based on style preference"""
        if len(x_data) < 2:
            return x_data, y_data
        
        if curve_style == "smooth":
            # Use interpolation for smooth curves
            x_smooth = np.linspace(min(x_data), max(x_data), 200)
            try:
                f = interp1d(x_data, y_data, kind='quadratic', fill_value='extrapolate')
                y_smooth = f(x_smooth)
            except ValueError:
                # Fallback to linear if quadratic fails
                f = interp1d(x_data, y_data, kind='linear', fill_value='extrapolate')
                y_smooth = f(x_smooth)
        else:
            # Use original data points
            x_smooth, y_smooth = x_data, y_data
        
        return x_smooth, y_smooth
    
    def _add_data_point_annotations(self, phase_data: List[CostCurveData]):
        """Add annotations for data points"""
        for data in phase_data:
            # Create annotation text
            annotation_text = f"<b>${data.cost_per_mwh:.0f}/MWh</b><br>{data.sub_label}"
            
            # Calculate dynamic positioning
            text_length = len(annotation_text)
            base_offset = 0.1
            width_factor = 0.002
            x_offset = base_offset + (text_length * width_factor)
            
            # Adjust y_offset for low points to avoid axis clash
            if data.cost_per_mwh < -150:  # Very low points near bottom
                y_offset = 25  # Move up significantly
            else:
                y_offset = 0  # Align horizontally with the data point
            
            self.fig.add_annotation(
                x=data.year + x_offset,
                y=data.cost_per_mwh + y_offset,
                text=annotation_text,
                showarrow=False,
                font=dict(size=14, color="white"),
                align='left',
                xanchor='left',
                yanchor='middle',
                bgcolor="rgba(0,0,0,0.7)",
                bordercolor="white",
                borderwidth=1,
                borderpad=3
            )
    
    def _add_benchmark_bands(self):
        """Add colored background bands for benchmark categories"""
        categories = ["Fossil Fuels", "Competing E-Fuels"]
        colors = ["rgba(255,0,0,0.15)", "rgba(0,0,255,0.15)"]
        
        for category, color in zip(categories, colors):
            benchmarks = [b for b in self.benchmark_data if b.category == category]
            if benchmarks:
                min_cost = min(b.cost_per_mwh for b in benchmarks)
                max_cost = max(b.cost_per_mwh for b in benchmarks)
                
                # Add background band
                self.fig.add_shape(
                    type="rect",
                    x0=2024, x1=2037,
                    y0=min_cost - 10, y1=max_cost + 10,
                    fillcolor=color,
                    line=dict(width=0),
                    layer="below"
                )
                
                # Add category label
                label_text = "Fossil Fuels" if category == "Fossil Fuels" else "Competing<br>E-Fuels"
                self.fig.add_annotation(
                    x=1.01,
                    y=0.5,
                    xref="paper",
                    yref="paper",
                    text=label_text,
                    showarrow=False,
                    font=dict(size=16, color="white"),
                    xanchor='left',
                    yanchor='middle',
                    align='left'
                )
    
    def _add_benchmark_lines(self):
        """Add horizontal lines for individual benchmarks"""
        for benchmark in self.benchmark_data:
            self.fig.add_hline(
                y=benchmark.cost_per_mwh,
                line_dash="dash",
                line_color=benchmark.color,
                line_width=1,
                annotation_text=benchmark.name,
                annotation_position="top left" if benchmark.cost_per_mwh > 0 else "bottom left",
                annotation_font_size=16,
                annotation_font_color="white"
            )
    
    def _add_blended_curve(self):
        """Add the blended curve starting from Phase 1 top"""
        phase1_data = [data for data in self.cost_data if data.phase == "Phase 1"]
        if not phase1_data:
            return
        
        # Find the highest point of Phase 1
        max_phase1_cost = max(data.cost_per_mwh for data in phase1_data)
        min_phase1_year = min(data.year for data in phase1_data)
        
        # Create blended curve from Phase 1 top to target
        start_year = min_phase1_year
        start_cost = max_phase1_cost
        target_cost = 15.0
        end_year = 2037
        
        x_blended = np.linspace(start_year, end_year, 200)
        decay_rate = 3.0
        
        y_blended = []
        for x in x_blended:
            progress = (x - start_year) / (end_year - start_year)
            y = start_cost * np.exp(-decay_rate * progress) + target_cost * (1 - np.exp(-decay_rate * progress))
            y_blended.append(y)
        
        y_blended = np.array(y_blended)
        
        # Add the blended curve
        self.fig.add_trace(go.Scatter(
            x=x_blended,
            y=y_blended,
            mode='lines',
            name='Blended Feedstock',
            line=dict(color='#00FF00', width=3),
            showlegend=False
        ))
        
        # Add blended curve label
        mid_idx = len(x_blended) // 2
        self.fig.add_annotation(
            x=x_blended[mid_idx],
            y=y_blended[mid_idx] - 10,
            text="Blended Feedstock",
            showarrow=False,
            font=dict(size=16, color='#00FF00'),
            align='center',
            xanchor='center',
            yanchor='top'
        )
    
    def _add_phase_curve_labels(self):
        """Add labels for the phase curves"""
        phases = ["Phase 1", "Phase 2"]
        
        for i, phase in enumerate(phases):
            phase_data = [data for data in self.cost_data if data.phase == phase]
            if not phase_data:
                continue
            
            # Sort by year and find middle point
            phase_data.sort(key=lambda x: x.year)
            x_phase = [data.year for data in phase_data]
            y_phase = [data.cost_per_mwh for data in phase_data]
            
            mid_idx = len(x_phase) // 2
            
            # Create label text
            if phase == "Phase 1":
                label_text = "Open-Loop Cost Curve<br><span style='font-size: 12px;'>We source aluminum externally.</span>"
                x_offset = -0.5
            else:
                label_text = "Closed-Loop Cost Curve<br><span style='font-size: 12px;'>We make our own aluminum.</span>"
                x_offset = 0.5
            
            self.fig.add_annotation(
                x=x_phase[mid_idx] + x_offset,
                y=y_phase[mid_idx] + 25,
                text=label_text,
                showarrow=False,
                font=dict(size=16, color='#708090'),
                align='center',
                xanchor='center',
                yanchor='middle'
            )
    
    def _update_layout(self):
        """Update the overall chart layout"""
        # Calculate cost range for y-axis
        all_costs = [data.cost_per_mwh for data in self.cost_data]
        all_costs.extend([benchmark.cost_per_mwh for benchmark in self.benchmark_data])
        cost_max = max(all_costs)
        cost_padding = 50
        
        self.fig.update_layout(
            title="Found Energy Aluminum Fuel Technology Cost Curve",
            xaxis_title="Year",
            yaxis_title="Cost ($/MWh)",
            height=1000,
            plot_bgcolor='black',
            paper_bgcolor='black',
            font=dict(color='white'),
            margin=dict(l=80, r=120, t=100, b=80),
            xaxis=dict(
                range=[2024, 2037],
                linecolor='white',
                gridcolor='rgba(255,255,255,0.1)',
                tickfont=dict(color='white')
            ),
            yaxis=dict(
                range=[-200, cost_max + cost_padding],
                linecolor='white',
                gridcolor='rgba(255,255,255,0.1)',
                tickfont=dict(color='white')
            ),
            showlegend=False
        )

def main():
    """Main application function"""
    st.title("Found Energy Cost Curve")
    st.markdown("Interactive visualization showing the projected cost reduction trajectory for Found Energy's Aluminum Fuel Technology across different phases and stages.")
    
    # Initialize app state
    app_state = AppState()
    
    # Load data
    with st.spinner("Loading data..."):
        try:
            data_loader = DataLoader()
            cost_data = data_loader.load_cost_curve_data()
            benchmark_data = data_loader.load_benchmark_data()
            
            app_state.cost_data = cost_data
            app_state.benchmark_data = benchmark_data
            app_state.data_loaded = True
            
        except Exception as e:
            st.error(f"Error loading data: {e}")
            return
    
    if app_state.data_loaded:
        # Sidebar controls
        st.sidebar.header("Controls")
        curve_style = st.sidebar.selectbox(
            "Curve Style",
            ["smooth", "linear"],
            index=0
        )
        
        # Create visualization
        visualizer = CostCurveVisualizer(cost_data, benchmark_data)
        fig = visualizer.create_visualization(curve_style)
        
        # Display the chart
        st.plotly_chart(fig, use_container_width=True)

if __name__ == "__main__":
    main()
