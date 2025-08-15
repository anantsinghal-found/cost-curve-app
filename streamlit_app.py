"""
Found Energy Cost Curve Visualization - Streamlit Web App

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
    
    def __init__(self, excel_path: str = "Cost Curve Analysis (1).xlsx"):
        self.excel_path = excel_path
        self._validate_file_exists()
    
    def _validate_file_exists(self) -> None:
        """Validate that the data file exists"""
        if not Path(self.excel_path).exists():
            raise FileNotFoundError(f"Data file not found: {self.excel_path}")
    
    def load_cost_curve_data(self) -> List[CostCurveData]:
        """Load and process cost curve data from Excel file"""
        try:
            # Read Sheet 2, using the second row (index 1) as the header
            df = pd.read_excel(self.excel_path, sheet_name=1, header=1)
            
            # Clean and process the data
            cost_curve_df = df[['Year', '$/MWh', 'Label', 'Sub-Label']].dropna(subset=['Year', '$/MWh'])
            cost_curve_df['Year'] = pd.to_numeric(cost_curve_df['Year'], errors='coerce')
            cost_curve_df['$/MWh'] = pd.to_numeric(cost_curve_df['$/MWh'], errors='coerce')
            
            # Convert to CostCurveData objects
            cost_data = []
            for _, row in cost_curve_df.iterrows():
                # Extract phase and stage information
                label = str(row['Label']) if pd.notna(row['Label']) else ""
                phase = self._extract_phase(label)
                stage = self._extract_stage(label)
                
                cost_data.append(CostCurveData(
                    year=row['Year'],
                    cost_per_mwh=row['$/MWh'],
                    label=label,
                    sub_label=str(row['Sub-Label']) if pd.notna(row['Sub-Label']) else "",
                    phase=phase,
                    stage=stage
                ))
            
            logger.info(f"Loaded {len(cost_data)} cost curve data points")
            return cost_data
            
        except Exception as e:
            logger.error(f"Error loading cost curve data: {e}")
            raise
    
    def load_benchmark_data(self) -> List[BenchmarkData]:
        """Load and process benchmark data from Excel file"""
        try:
            df = pd.read_excel(self.excel_path, sheet_name=1, header=1)
            
            # Extract benchmark data
            benchmarks = df[['Benchmark', '$/MWh.1']].dropna(subset=['Benchmark', '$/MWh.1'])
            
            benchmark_data = []
            for _, row in benchmarks.iterrows():
                name = str(row['Benchmark'])
                cost = float(row['$/MWh.1'])
                
                # Categorize benchmarks
                if 'natural gas' in name.lower():
                    category = 'Fossil Fuels'
                    color = 'red'
                else:
                    category = 'Competing E-Fuels'
                    color = 'purple'
                
                # Add transport note for specific fuels
                if name.strip().lower() in ['green ammonia', 'green hydrogen']:
                    name += ' (excl. transport)'
                
                benchmark_data.append(BenchmarkData(
                    name=name,
                    cost_per_mwh=cost,
                    category=category,
                    color=color
                ))
            
            # Add additional benchmark for Natural Gas with Carbon Penalty
            benchmark_data.append(BenchmarkData(
                name="Natural Gas, Domestic + $100 Carbon Penalty",
                cost_per_mwh=60.0,
                category='Fossil Fuels',
                color='red'
            ))
            
            logger.info(f"Loaded {len(benchmark_data)} benchmark data points")
            return benchmark_data
            
        except Exception as e:
            logger.error(f"Error loading benchmark data: {e}")
            raise
    
    def _extract_phase(self, label: str) -> str:
        """Extract phase information from label"""
        if 'phase 1' in label.lower():
            return 'Phase 1'
        elif 'phase 2' in label.lower():
            return 'Phase 2'
        return 'Unknown'
    
    def _extract_stage(self, label: str) -> str:
        """Extract stage information from label"""
        if 'stage 1' in label.lower():
            return 'Stage 1'
        elif 'stage 2' in label.lower():
            return 'Stage 2'
        elif 'stage 3' in label.lower():
            return 'Stage 3'
        return 'Unknown'

class CostCurveAnalyzer:
    """Handles analysis and calculations for cost curve data"""
    
    def __init__(self, cost_data: List[CostCurveData], benchmark_data: List[BenchmarkData]):
        self.cost_data = cost_data
        self.benchmark_data = benchmark_data
    
    def get_phase_data(self, phase: str) -> List[CostCurveData]:
        """Get data for a specific phase"""
        return [data for data in self.cost_data if data.phase == phase]
    
    def get_benchmark_by_category(self, category: str) -> List[BenchmarkData]:
        """Get benchmarks by category"""
        return [data for data in self.benchmark_data if data.category == category]
    
    def calculate_cost_reduction(self, phase: str) -> float:
        """Calculate total cost reduction for a phase"""
        phase_data = self.get_phase_data(phase)
        if len(phase_data) < 2:
            return 0.0
        
        sorted_data = sorted(phase_data, key=lambda x: x.year)
        return sorted_data[0].cost_per_mwh - sorted_data[-1].cost_per_mwh
    
    def get_timeline_range(self) -> Tuple[float, float]:
        """Get the timeline range for the cost curve"""
        years = [data.year for data in self.cost_data]
        return min(years), max(years)
    
    def get_cost_range(self) -> Tuple[float, float]:
        """Get the cost range for the cost curve"""
        costs = [data.cost_per_mwh for data in self.cost_data]
        return min(costs), max(costs)

class CostCurveVisualizer:
    """Handles creation of cost curve visualizations"""
    
    def __init__(self, analyzer: CostCurveAnalyzer):
        self.analyzer = analyzer
        
    def create_cost_curve_chart(self, 
                               show_phase_1: bool = True,
                               show_phase_2: bool = True, 
                               show_benchmarks: bool = True,
                               curve_style: str = "Smooth") -> go.Figure:
        """Create the main cost curve visualization"""
        
        fig = go.Figure()
        
        # Add Phase 1 curve
        if show_phase_1:
            self._add_phase_curve(fig, "Phase 1", curve_style)
        
        # Add Phase 2 curve  
        if show_phase_2:
            self._add_phase_curve(fig, "Phase 2", curve_style)
        
        # Add Blended curve
        self._add_blended_curve(fig, curve_style)
        
        # Add benchmark bands
        if show_benchmarks:
            self._add_benchmark_bands(fig)
            self._add_benchmark_lines(fig)
        
        # Update layout
        self._update_layout(fig)
        
        return fig
    
    def _add_phase_curve(self, fig: go.Figure, phase: str, curve_style: str) -> None:
        """Add a phase curve to the figure"""
        phase_data = self.analyzer.get_phase_data(phase)
        if not phase_data:
            return
            
        # Sort by year
        phase_data = sorted(phase_data, key=lambda x: x.year)
        x_data = [data.year for data in phase_data]
        y_data = [data.cost_per_mwh for data in phase_data]
        
        # Create smooth curve
        x_smooth, y_smooth = self._create_smooth_curve(x_data, y_data, phase, curve_style)
        
        # Add the curve line
        fig.add_trace(go.Scatter(
            x=x_smooth,
            y=y_smooth,
            mode='lines',
            name=f'{phase} Curve',
            line=dict(color='#708090', width=3),  # Slate gray - duller than royal blue
            hoverinfo='skip',
            showlegend=False
        ))
        
        # Add data point markers
        fig.add_trace(go.Scatter(
            x=x_data,
            y=y_data,
            mode='markers',
            name=f'{phase} Data Points',
            marker=dict(color='#708090', size=12, symbol='circle'),  # Slate gray to match curve
            hovertemplate='<b>%{text}</b><br>Year: %{x}<br>Cost: $%{y:.2f}/MWh<extra></extra>',
            text=[data.label for data in phase_data],
            showlegend=False
        ))
        
        # Add annotations for data points
        self._add_data_point_annotations(fig, phase_data)
        
        # Add curve label
        self._add_phase_curve_label(fig, x_smooth, y_smooth, phase)
    
    def _add_phase_curve_label(self, fig: go.Figure, x_smooth: np.ndarray, y_smooth: np.ndarray, phase: str) -> None:
        """Add a label for the phase curve"""
        # Position label at the middle of the curve
        label_idx = len(x_smooth) // 2  # Middle of the curve
        if phase == "Phase 1":
            y_offset = 155   # Above the curve (same level as Phase 2)
            x_offset = -0.5  # Move slightly to the left
        else:  # Phase 2
            y_offset = 25   # Above the curve
            x_offset = 0.5   # Move slightly to the right
        
        # Create text with explanatory note for both curves
        if phase == "Phase 1":
            label_text = "<b>Open-Loop Cost Curve</b><br><span style='font-size:12px'>          We source aluminum externally.</span>"
        else:
            label_text = "<b>Closed-Loop Cost Curve</b><br><span style='font-size:12px'> We make our own aluminum.</span>"
            
        fig.add_annotation(
            x=x_smooth[label_idx] + x_offset,
            y=y_smooth[label_idx] + y_offset,
            text=label_text,
            showarrow=False,
            font=dict(size=14, color='#708090'),  # Slate gray to match curves
            align='center',
            xanchor='center',
            yanchor='middle',

        )
    
    def _create_smooth_curve(self, x_data: List[float], y_data: List[float], 
                           phase: str, curve_style: str) -> Tuple[np.ndarray, np.ndarray]:
        """Create smooth curve through data points"""
        
        if len(x_data) < 2:
            return np.array(x_data), np.array(y_data)
        
        # Handle Phase 2 extension (start from higher point)
        if phase == "Phase 2":
            # Add extension point before first data point
            x_before = x_data[0] - (x_data[1] - x_data[0]) if len(x_data) > 1 else x_data[0] - 1
            y_before = 290  # Start at $290/MWh as established
            x_extended = [x_before] + x_data
            y_extended = [y_before] + y_data
        else:
            x_extended = x_data
            y_extended = y_data
        
        # Create smooth interpolation
        x_smooth = np.linspace(min(x_extended), max(x_extended), 200)
        
        if curve_style == "Linear":
            f = interp1d(x_extended, y_extended, kind='linear', fill_value='extrapolate')
        elif curve_style == "Quadratic" and len(x_extended) >= 3:
            f = interp1d(x_extended, y_extended, kind='quadratic', fill_value='extrapolate')
        else:  # Smooth (default)
            if len(x_extended) >= 3:
                f = interp1d(x_extended, y_extended, kind='quadratic', fill_value='extrapolate')
            else:
                f = interp1d(x_extended, y_extended, kind='linear', fill_value='extrapolate')
        
        y_smooth = f(x_smooth)
        
        return x_smooth, y_smooth
    
    def _add_data_point_annotations(self, fig: go.Figure, phase_data: List[CostCurveData]) -> None:
        """Add annotations for data points"""
        for i, data in enumerate(phase_data):
            # Skip annotation for the final data point in 2035 if it exists
            if data.year == 2035:
                continue
                
            # Make text more compact on a single line when possible
            if len(data.sub_label) <= 20:
                annotation_text = f"<b>${data.cost_per_mwh:.2f}/MWh</b> - {data.sub_label}"
            else:
                annotation_text = (
                    f"<b>${data.cost_per_mwh:.2f}/MWh</b><br>"
                    f"{data.sub_label}"
                )
            
            # Calculate x_offset based on estimated text width to avoid clashing
            # Estimate text width based on character count (rough approximation)
            text_length = len(annotation_text.replace('<b>', '').replace('</b>', '').replace('<br>', ' '))
            base_offset = 0.1  # Minimum distance from data point
            width_factor = 0.002  # Additional offset per character
            x_offset = base_offset + (text_length * width_factor)
            
            # Adjust y_offset for low points to avoid axis clash
            if data.cost_per_mwh < -150:  # Very low points near bottom
                y_offset = 25  # Move up significantly
            else:
                y_offset = 0  # Align horizontally with the data point
            
            fig.add_annotation(
                x=data.year + x_offset,
                y=data.cost_per_mwh + y_offset,
                text=annotation_text,
                showarrow=False,
                font=dict(size=14, color='black'),
                align='left',  # Left-align text to start from the calculated position
                xanchor='left',  # Anchor from the left edge of the text
                yanchor='middle',  # Center vertically on the data point
                bgcolor='rgba(255,255,255,0.85)',
                bordercolor='rgba(0,0,0,0.15)',
                borderwidth=1,
                borderpad=3
            )
    
    def _add_benchmark_bands(self, fig: go.Figure) -> None:
        """Add colored bands for benchmark categories"""
        
        # Fossil Fuels band (red)
        fossil_benchmarks = self.analyzer.get_benchmark_by_category('Fossil Fuels')
        if len(fossil_benchmarks) >= 2:
            y_values = [b.cost_per_mwh for b in fossil_benchmarks]
            y_min, y_max = min(y_values), max(y_values)
            
            fig.add_shape(
                type='rect',
                xref='paper', yref='y',
                x0=0, x1=1, y0=y_min, y1=y_max,
                fillcolor='rgba(255,0,0,0.15)',
                line=dict(width=0),
                layer='below'
            )
            
            # Add band label on the right side outside the plot area
            fig.add_annotation(
                x=1.01, y=(y_min + y_max) / 2,
                xref='paper', yref='y',
                text="Fossil Fuels",
                showarrow=False,
                font=dict(size=16, color='red'),
                xanchor='left'
            )
        
        # Competing E-Fuels band (purple)
        efuel_benchmarks = self.analyzer.get_benchmark_by_category('Competing E-Fuels')
        if len(efuel_benchmarks) >= 2:
            y_values = [b.cost_per_mwh for b in efuel_benchmarks]
            y_min, y_max = min(y_values), max(y_values)
            
            fig.add_shape(
                type='rect',
                xref='paper', yref='y',
                x0=0, x1=1, y0=y_min, y1=y_max,
                fillcolor='rgba(128,0,128,0.15)',
                line=dict(width=0),
                layer='below'
            )
            
            # Add band label on the right side outside the plot area
            fig.add_annotation(
                x=1.01, y=(y_min + y_max) / 2,
                xref='paper', yref='y',
                text="Competing<br>E-Fuels",
                showarrow=False,
                font=dict(size=16, color='purple'),
                xanchor='left'
            )
    
    def _add_benchmark_lines(self, fig: go.Figure) -> None:
        """Add horizontal lines for individual benchmarks"""
        for benchmark in self.analyzer.benchmark_data:
            line_color = benchmark.color
            
            # Position label based on benchmark type - all on left side
            if 'green hydrogen' in benchmark.name.lower():
                position = 'bottom left'
            else:
                position = 'top left'
            
            label_text = f"{benchmark.name}: ${benchmark.cost_per_mwh:,.2f}"
            
            fig.add_hline(
                y=benchmark.cost_per_mwh,
                line_dash='dash',
                line_color=line_color,
                annotation_text=label_text,
                annotation_position=position,
                                 annotation_font_size=16
             )
    
    def _add_blended_curve(self, fig: go.Figure, curve_style: str) -> None:
        """Add blended curve starting from Phase 1 intersection with carbon penalty benchmark"""
        # Get Phase 1 data
        phase1_data = self.analyzer.get_phase_data("Phase 1")
        if not phase1_data:
            return
        
        # Sort by year
        phase1_data = sorted(phase1_data, key=lambda x: x.year)
        
        # Find the carbon penalty benchmark at $60
        carbon_penalty_cost = 60.0
        
        # Create Phase 1 curve to find intersection
        x_phase1 = [data.year for data in phase1_data]
        y_phase1 = [data.cost_per_mwh for data in phase1_data]
        
        # Create interpolation for Phase 1
        if len(x_phase1) >= 2:
            x_interp = np.linspace(min(x_phase1), max(x_phase1), 1000)
            f1 = interp1d(x_phase1, y_phase1, kind='quadratic', fill_value='extrapolate')
            y_interp = f1(x_interp)
            
            # Start blended curve at the beginning of Phase 1 (top of the curve)
            intersection_year = min(x_phase1)
            intersection_cost = max(y_phase1)  # Start at the highest cost point (top of Phase 1)
            
            # Set target to settle lower
            target_cost = 15.0
            
            # Create blended curve from start of Phase 1 to end
            end_year = 2037  # Extend slightly beyond 2036 for smoother ending
            x_blended = np.linspace(intersection_year, end_year, 200)
            
            # Use exponential decay for smooth transition
            decay_rate = 3.0  # Reduced decay rate for smoother curve
            y_blended = []
            for x in x_blended:
                progress = (x - intersection_year) / (end_year - intersection_year)
                y = intersection_cost * np.exp(-decay_rate * progress) + target_cost * (1 - np.exp(-decay_rate * progress))
                y_blended.append(y)
            
            y_blended = np.array(y_blended)
            
            # Add the blended curve
            fig.add_trace(go.Scatter(
                x=x_blended,
                y=y_blended,
                mode='lines',
                name='Blended Phase 1 & 2',
                line=dict(color='#00FF00', width=3),  # Vibrant lime green
                hoverinfo='skip',
                showlegend=False
            ))
            
            # Add annotation for the blended curve (positioned at the middle)
            mid_idx = len(x_blended) // 2  # Middle of the curve
            fig.add_annotation(
                x=x_blended[mid_idx],
                y=y_blended[mid_idx] - 10,  # Position below the curve
                text="<b>Blended Feedstock</b><br>Commercial Pathway",
                showarrow=False,
                font=dict(size=18, color='#00FF00'),
                align='center',
                xanchor='center',
                yanchor='top'  # Anchor from top since label is below
            )
     
    def _update_layout(self, fig: go.Figure) -> None:
        """Update the figure layout"""
        timeline_start, timeline_end = self.analyzer.get_timeline_range()
        cost_min, cost_max = self.analyzer.get_cost_range()
        
        # Add some padding to the ranges
        year_padding = (timeline_end - timeline_start) * 0.1
        cost_padding = (cost_max - cost_min) * 0.1
        
        fig.update_layout(
            title={
                'text': 'Found Energy Aluminum Fuel Technology Cost Curve',
                'font': {'size': 24},
                'x': 0.5,
                'xanchor': 'center'
            },
            xaxis=dict(
                title='Year',
                title_font=dict(size=18),
                tickfont=dict(size=14),
                showgrid=False,
                showline=True,
                linecolor='white',
                linewidth=2,
                range=[timeline_start - year_padding, timeline_end + year_padding]
            ),
            yaxis=dict(
                title='Levelized Cost of Heat ($/MWh)',
                title_font=dict(size=18),
                tickfont=dict(size=14),
                showgrid=False,
                showline=True,
                linecolor='white',
                linewidth=2,
                range=[-200, cost_max + cost_padding]
            ),
            template='plotly_white',
            showlegend=False,
            height=1000,
            margin=dict(l=100, r=120, t=100, b=100)
        )

class AppState:
    """Manages application state and user interactions"""
    
    def __init__(self):
        self.initialize_session_state()
    
    def initialize_session_state(self) -> None:
        """Initialize Streamlit session state variables"""
        if 'data_loaded' not in st.session_state:
            st.session_state.data_loaded = False
        
        if 'show_phase_1' not in st.session_state:
            st.session_state.show_phase_1 = True
        
        if 'show_phase_2' not in st.session_state:
            st.session_state.show_phase_2 = True
        
        if 'show_benchmarks' not in st.session_state:
            st.session_state.show_benchmarks = True
        
        if 'curve_style' not in st.session_state:
            st.session_state.curve_style = 'Smooth'

def main():
    """Main application entry point"""
    
    # App header
    st.title("Found Energy Cost Curve Visualization")
    st.markdown("Interactive visualization showing the projected cost reduction of Found Energy's aluminum fuel technology across development phases, compared to competing energy sources.")
    
    # Initialize app state
    app_state = AppState()
    
    # Sidebar for controls
    with st.sidebar:
        st.header("Controls")
        st.markdown("---")
        
        # Data loading section
        st.subheader("Data")
        if st.button("Reload Data", help="Reload data from Excel file"):
            st.session_state.data_loaded = False
            st.rerun()
        
        # Display options
        st.subheader("Display Options")
        st.session_state.show_phase_1 = st.checkbox("Show Phase 1", value=st.session_state.show_phase_1)
        st.session_state.show_phase_2 = st.checkbox("Show Phase 2", value=st.session_state.show_phase_2)
        st.session_state.show_benchmarks = st.checkbox("Show Benchmarks", value=st.session_state.show_benchmarks)
        
        # Curve style options
        st.subheader("Curve Style")
        st.session_state.curve_style = st.selectbox(
            "Interpolation Method",
            ["Smooth", "Linear", "Quadratic"],
            index=0,
            help="Choose how to interpolate between data points"
        )
        
        # Chart export options
        st.subheader("Export")
        if st.button("Download Chart Data", help="Download the chart data as CSV"):
            # This will be implemented when the button is clicked
            pass
    
    # Main content area
    try:
        # Load data
        if not st.session_state.data_loaded:
            with st.spinner("Loading data..."):
                data_loader = DataLoader()
                cost_data = data_loader.load_cost_curve_data()
                benchmark_data = data_loader.load_benchmark_data()
                
                # Store in session state
                st.session_state.cost_data = cost_data
                st.session_state.benchmark_data = benchmark_data
                st.session_state.data_loaded = True
        
        # Create analyzer with loaded data
        analyzer = CostCurveAnalyzer(
            st.session_state.cost_data, 
            st.session_state.benchmark_data
        )
        
        # Create visualizer
        visualizer = CostCurveVisualizer(analyzer)
        

        
        # Main visualization
        
        # Create and display the chart
        fig = visualizer.create_cost_curve_chart(
            show_phase_1=st.session_state.show_phase_1,
            show_phase_2=st.session_state.show_phase_2,
            show_benchmarks=st.session_state.show_benchmarks,
            curve_style=st.session_state.curve_style
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Chart controls and info
        with st.expander("Chart Information"):
            st.markdown("""
            **Interactive Features:**
            - **Zoom**: Use mouse wheel or click and drag to zoom
            - **Pan**: Hold and drag to move around the chart
            - **Hover**: Hover over data points for detailed information
            - **Reset**: Double-click to reset zoom
            
            **Chart Elements:**
            - **Blue Line**: Cost curve showing technology progression
            - **Blue Circles**: Actual data points from analysis
            - **Red Band**: Fossil fuel cost range for comparison
            - **Purple Band**: Competing e-fuels cost range
            - **Dashed Lines**: Individual benchmark costs
            """)
        
        # Data preview
        with st.expander("Data Preview"):
            st.subheader("Cost Curve Data")
            cost_df = pd.DataFrame([
                {
                    'Year': data.year,
                    'Cost ($/MWh)': data.cost_per_mwh,
                    'Phase': data.phase,
                    'Stage': data.stage,
                    'Label': data.label
                }
                for data in st.session_state.cost_data
            ])
            st.dataframe(cost_df, use_container_width=True)
            
            st.subheader("Benchmark Data")
            benchmark_df = pd.DataFrame([
                {
                    'Name': data.name,
                    'Cost ($/MWh)': data.cost_per_mwh,
                    'Category': data.category
                }
                for data in st.session_state.benchmark_data
            ])
            st.dataframe(benchmark_df, use_container_width=True)
    
    except FileNotFoundError as e:
        st.error(f"Error: {e}")
        st.info("Please ensure the Excel file 'Cost Curve Analysis (1).xlsx' is in the project directory.")
    
    except Exception as e:
        st.error(f"An error occurred: {e}")
        logger.error(f"Application error: {e}")

if __name__ == "__main__":
    main() 