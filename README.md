# Found Energy Cost Curve Visualization

An interactive web application for visualizing and analyzing Found Energy's Aluminum Fuel Technology cost curve projections.

## Features

- **Interactive Cost Curve Visualization**: Dynamic charts showing cost progression across development phases
- **Phase Analysis**: Compare Phase 1 (Open-Loop) and Phase 2 (Closed-Loop) cost curves
- **Benchmark Comparison**: Compare against fossil fuels and competing e-fuels
- **Real-time Controls**: Toggle visibility of different chart elements
- **Data Export**: Download chart data for further analysis
- **Responsive Design**: Optimized for desktop and mobile viewing

## Technology Stack

- **Frontend**: Streamlit
- **Data Processing**: Pandas, NumPy, SciPy
- **Visualization**: Plotly
- **Data Source**: Excel files (.xlsx)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/anantsinghal-found/cost-curve-app.git
cd cost-curve-app
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Ensure your data file `Cost Curve Analysis (1).xlsx` is in the project directory

## Usage

### Local Development
```bash
streamlit run streamlit_app.py
```

### Deployment
The app can be deployed to Streamlit Cloud or any other Streamlit-compatible hosting platform.

## Data Structure

The app expects an Excel file with the following structure:
- **Sheet 2**: Contains cost curve data with columns: Year, $/MWh, Label, Sub-Label, Benchmark, $/MWh.1

## Project Structure

```
cost-curve-app/
├── streamlit_app.py          # Main application file
├── requirements.txt          # Python dependencies
├── README.md                # This file
├── .gitignore               # Git ignore rules
└── Cost Curve Analysis (1).xlsx  # Data file (not in repo)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

This project is proprietary to Found Energy.

## Contact

For questions or support, contact the development team. 