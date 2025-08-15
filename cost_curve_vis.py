import pandas as pd
import plotly.graph_objects as go
import numpy as np
from scipy.interpolate import interp1d

# Read Sheet 2, using the second row (index 1) as the header
excel_path = 'Cost Curve Analysis (1).xlsx'
df = pd.read_excel(excel_path, sheet_name=1, header=1)

# Drop rows where Year or $/MWh is NaN (to avoid plotting empty points)
cost_curve_df = df[['Year', '$/MWh', 'Label', 'Sub-Label']].dropna(subset=['Year', '$/MWh'])
cost_curve_df['Year'] = pd.to_numeric(cost_curve_df['Year'], errors='coerce')
cost_curve_df['$/MWh'] = pd.to_numeric(cost_curve_df['$/MWh'], errors='coerce')

fig = go.Figure()

# Identify the index of Phase 1 Stage 3 and Phase 2 Stage 1
idx_p1s3 = cost_curve_df[cost_curve_df['Label'].str.contains('Phase 1 Stage 3', case=False, na=False)].index[0]
idx_p2s1 = cost_curve_df[cost_curve_df['Label'].str.contains('Phase 2 Stage 1', case=False, na=False)].index[0]

# Identify indices for Phase 1 and Phase 2
phase1_mask = cost_curve_df['Label'].str.contains('Phase 1', case=False, na=False)
phase2_mask = cost_curve_df['Label'].str.contains('Phase 2', case=False, na=False)

# Phase 1 line - create exponential curve through all data points
phase1_df = cost_curve_df[phase1_mask]
if not phase1_df.empty:
    x_phase1 = phase1_df['Year'].to_numpy()
    y_phase1 = phase1_df['$/MWh'].to_numpy()
    
    # Create curve that passes through all data points exactly
    x_smooth = np.linspace(min(x_phase1), max(x_phase1), 200)
    
    if len(x_phase1) > 1:
        # Use quadratic interpolation to ensure the curve passes through all data points exactly
        f = interp1d(x_phase1, y_phase1, kind='quadratic', fill_value='extrapolate')
    y_smooth = f(x_smooth)
    else:
        # If only one point, create flat line
        y_smooth = np.full_like(x_smooth, y_phase1[0])
    
    fig.add_trace(go.Scatter(
        x=x_smooth,
        y=y_smooth,
        mode='lines',
        name='Phase 1',
        line=dict(color='royalblue', width=3),
        hoverinfo='skip',
        showlegend=False
    ))

    # Add data points as markers on the curve
    fig.add_trace(go.Scatter(
        x=x_phase1,
        y=y_phase1,
        mode='markers',
        name='Phase 1 Data Points',
        marker=dict(color='royalblue', size=12, symbol='circle'),
        hoverinfo='skip',
        showlegend=False
    ))

# Phase 2 line - create smooth curve through all data points
phase2_df = cost_curve_df[phase2_mask]
if not phase2_df.empty:
    # Only include years >= 2029
    phase2_df = phase2_df[phase2_df['Year'] >= 2029.0]
    x_phase2 = phase2_df['Year'].to_numpy()
    y_phase2 = phase2_df['$/MWh'].to_numpy()
    
    # Add extension points for smooth curve
    x_extended = list(x_phase2)
    y_extended = list(y_phase2)
    
    if len(x_phase2) > 1:
        # Add point before first data point for smooth extension backwards
        x_before = x_phase2[0] - (x_phase2[1] - x_phase2[0])
        y_before = 290  # Start exactly at $290/MWh
        x_extended.insert(0, x_before)
        y_extended.insert(0, y_before)
        
        # Add point after last data point for smooth extension forwards
        x_after = x_phase2[-1] + (x_phase2[-1] - x_phase2[-2])
        y_after = y_phase2[-1] + (y_phase2[-1] - y_phase2[-2])
        x_extended.append(x_after)
        y_extended.append(y_after)
        
        # Create smooth curve using cubic interpolation that passes through all data points
        x_smooth = np.linspace(min(x_extended), max(x_extended), 200)
        f = interp1d(x_extended, y_extended, kind='cubic', fill_value='extrapolate')
        y_smooth = f(x_smooth)
    else:
        # If only one point, add extension point before it
        x_before = x_phase2[0] - 1
        y_before = 290  # Start exactly at $290/MWh
        x_extended = [x_before, x_phase2[0]]
        y_extended = [y_before, y_phase2[0]]
        
        x_smooth = np.linspace(min(x_extended), max(x_extended), 200)
        f = interp1d(x_extended, y_extended, kind='linear', fill_value='extrapolate')
        y_smooth = f(x_smooth)
    
    fig.add_trace(go.Scatter(
        x=x_smooth,
        y=y_smooth,
        mode='lines',
        name='Phase 2',
        line=dict(color='royalblue', width=3),
        hoverinfo='skip',
        showlegend=False
    ))
    
    # Add data points as markers on the curve
    fig.add_trace(go.Scatter(
        x=x_phase2,
        y=y_phase2,
        mode='markers',
        name='Phase 2 Data Points',
        marker=dict(color='royalblue', size=12, symbol='circle'),
        hoverinfo='skip',
        showlegend=False
    ))

# Extend the Phase 2 trendline to 2042 by linear extrapolation
if len(cost_curve_df['Year'].iloc[idx_p2s1:]) >= 2:
    x_phase2 = cost_curve_df['Year'].iloc[idx_p2s1:]
    y_phase2 = cost_curve_df['$/MWh'].iloc[idx_p2s1:]
    # Use the last two points for linear extrapolation
    x0, x1 = x_phase2.iloc[-2], x_phase2.iloc[-1]
    y0, y1 = y_phase2.iloc[-2], y_phase2.iloc[-1]
    # Linear extrapolation to 2042
    y_2042 = y1 + (y1 - y0) / (x1 - x0) * (2042 - x1)
    fig.add_trace(go.Scatter(
        x=[x1, 2042],
        y=[y1, y_2042],
        mode='lines',
        line=dict(color='royalblue', width=3),
        showlegend=False,
        hoverinfo='skip'
    ))

# Add the green arrow for the transition (no label at the tip)
x0 = cost_curve_df['Year'].iloc[idx_p1s3]
y0 = cost_curve_df['$/MWh'].iloc[idx_p1s3]
x1 = cost_curve_df['Year'].iloc[idx_p2s1]
y1 = cost_curve_df['$/MWh'].iloc[idx_p2s1]
# Overlay a short green arrowhead at the end
arrow_length = 0.15 * ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / (abs(x1 - x0) + abs(y1 - y0) + 1e-6)
arrow_x = x1 - (x1 - x0) * arrow_length
arrow_y = y1 - (y1 - y0) * arrow_length
fig.add_annotation(
    x=x1, y=y1, ax=arrow_x, ay=arrow_y,
    xref='x', yref='y', axref='x', ayref='y',
    text='',
    showarrow=False,
    arrowhead=3,
    arrowsize=2,
    arrowwidth=3,
    arrowcolor='green',
)

# Add annotations for each data point, offsetting y position to avoid overlap
for i, row in cost_curve_df.iterrows():
    # Skip annotation for the final data point in 2035
    if row['Year'] == 2035:
        continue
    # Custom offset for Phase 1 Stage 1
    if str(row['Label']).strip().lower() == 'phase 1 stage 1':
        x_offset = 1.0  # move further right
        y_offset = 10   # move slightly up
        label_x = row['Year'] + x_offset
        label_y = row['$/MWh'] + y_offset
    else:
        x_offset = 0
        y_offset = 20 if i % 2 == 0 else -30  # alternate label positions for clarity
        label_x = row['Year'] + x_offset
        label_y = row['$/MWh'] + y_offset
    label_text = (
        f"<span style='font-weight:bold;font-size:20px'>$ {row['$/MWh']:.2f} /MWh</span><br>"
        f"<span style='font-weight:bold;font-size:22px'>{row['Label']}</span><br>"
        f"<span style='font-size:14px'>{row['Sub-Label']}</span>"
    )
    fig.add_annotation(
        x=label_x,
        y=label_y,
        text=label_text,
        showarrow=False,
        font=dict(size=18, color='black'),
        align='center',
        xanchor='center',
        yanchor='bottom' if y_offset > 0 else 'top',
        bgcolor='rgba(255,255,255,0.7)',
        bordercolor='rgba(0,0,0,0.1)',
        borderpad=4
    )

# Add horizontal dashed lines for each benchmark
benchmarks = df[['Benchmark', '$/MWh.1']].dropna(subset=['Benchmark', '$/MWh.1'])
for _, row in benchmarks.iterrows():
    try:
        y_val = float(row['$/MWh.1'])
        label = str(row['Benchmark'])
        # Add note for ammonia and hydrogen
        if label.strip().lower() in ['green ammonia', 'green hydrogen']:
            label += ' (not including transport)'
        label_with_value = f"{label}: ${y_val:,.2f}"
        # Color logic for benchmarks
        if 'natural gas' in label.strip().lower():
            line_color = 'red'
        else:
            line_color = 'purple'
        if 'green hydrogen' in label.strip().lower():
            # Move 'Green Hydrogen' label down
            fig.add_hline(y=y_val, line_dash='dash', line_color=line_color, annotation_text=label_with_value, annotation_position='bottom right', annotation_font_size=18)
        else:
            fig.add_hline(y=y_val, line_dash='dash', line_color=line_color, annotation_text=label_with_value, annotation_position='top right', annotation_font_size=18)
    except Exception:
        continue

# Find the y-values for the two natural gas benchmarks
ng_benchmarks = benchmarks[benchmarks['Benchmark'].str.lower().str.contains('natural gas')]
if len(ng_benchmarks) == 2:
    y_ng1 = float(ng_benchmarks['$/MWh.1'].iloc[0])
    y_ng2 = float(ng_benchmarks['$/MWh.1'].iloc[1])
    y_band_min = min(y_ng1, y_ng2)
    y_band_max = max(y_ng1, y_ng2)
    # Add a translucent red band
    fig.add_shape(
        type='rect',
        xref='paper', yref='y',
        x0=0, x1=1, y0=y_band_min, y1=y_band_max,
        fillcolor='rgba(255,0,0,0.15)',
        line=dict(width=0),
        layer='below'
    )
    # Add a label for the band between center and right (not bold)
    fig.add_annotation(
        x=0.7, y=(y_band_min + y_band_max) / 2,
        xref='paper', yref='y',
        text="Fossil Fuels",
        showarrow=False,
        font=dict(size=22, color='red', family='Arial'),
        align='center',
        xanchor='center',
        yanchor='middle',
        bgcolor='rgba(255,255,255,0.7)',
        bordercolor='rgba(255,0,0,0.2)',
        borderpad=6
    )

# Find the y-values for the E-Fuels benchmarks: Green Hydrogen, Green Ammonia, SAFs, E-Methanol
fuel_labels = ['green hydrogen', 'green ammonia', 'safs', 'e-methanol']
efuel_benchmarks = benchmarks[benchmarks['Benchmark'].str.lower().str.strip().isin(fuel_labels)]
if len(efuel_benchmarks) >= 2:
    y_efuel_min = efuel_benchmarks['$/MWh.1'].astype(float).min()
    y_efuel_max = efuel_benchmarks['$/MWh.1'].astype(float).max()
    # Add a translucent purple band
    fig.add_shape(
        type='rect',
        xref='paper', yref='y',
        x0=0, x1=1, y0=y_efuel_min, y1=y_efuel_max,
        fillcolor='rgba(128,0,128,0.15)',
        line=dict(width=0),
        layer='below'
    )
    # Add a label for the band between center and right (not bold)
    fig.add_annotation(
        x=0.7, y=(y_efuel_min + y_efuel_max) / 2,
        xref='paper', yref='y',
        text="Competing E-Fuels",
        showarrow=False,
        font=dict(size=22, color='purple', family='Arial'),
        align='center',
        xanchor='center',
        yanchor='middle',
        bgcolor='rgba(255,255,255,0.7)',
        bordercolor='rgba(128,0,128,0.2)',
        borderpad=6
    )

fig.update_layout(
    title='Found Energy Aluminum Fuel Technology Cost Curve',
    title_font_size=28,
    xaxis_title='Year',
    yaxis_title='Levelized Cost of Heat ($/MWh)',
    xaxis=dict(title_font=dict(size=22), tickfont=dict(size=18), showgrid=False, showline=True, linecolor='black', linewidth=2, mirror=False, range=[cost_curve_df['Year'].min(), 2035]),
    yaxis=dict(title_font=dict(size=22), tickfont=dict(size=18), showgrid=False, showline=True, linecolor='black', linewidth=2, mirror=False, range=[-200, 320]),
    template='plotly_white',
    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1, font=dict(size=18))
)

fig.write_html('cost_curve_plot.html')
fig.show()
