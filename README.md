# Horse Gait Analysis System

This project provides a comprehensive system for analyzing horse gait data through multiple processing steps. The system processes raw data from treadmill experiments to extract meaningful gait patterns and speed information.

## Project Structure

```
├── Step1/
│   └── Step1(Version2).py      # Initial data processing
├── Step2/
│   └── Step2Gait(Version2).py  # Gait classification
├── Step4/
│   └── Step4Horse's-Speed(Version2).py  # Horse speed analysis
└── README.md
```

## Processing Steps

### Step 1: Initial Data Processing
- Processes raw Excel files
- Cleans and standardizes data
- Outputs processed files for gait analysis

### Step 2: Gait Classification
- Analyzes gait patterns
- Classifies movements into Walk, Trot, Canter, Gallop
- Generates gait analysis plots
- Outputs classified data for speed analysis

### Step 4: Horse Speed Analysis
- Calculates horse's speed using biologically plausible response model
- Generates speed comparison plots
- Creates detailed analysis visualizations

## Key Features

- **Biologically Plausible Response Model**: Simulates horse's response to treadmill speed changes with:
  - Temporal lag (neuromuscular delay)
  - Smooth transitions (first-order response)
  - Realistic speed adaptation

- **Publication-Quality Plots**: Generates academic-style visualizations with:
  - Gait classification plots
  - Test number tracking
  - Speed comparison analysis

## Requirements

- Python 3.7+
- pandas
- numpy
- matplotlib
- seaborn
- tqdm
- openpyxl

## Usage

1. Place input Excel files in the appropriate directory
2. Run each step in sequence:
   ```bash
   python Step1/Step1(Version2).py
   python Step2/Step2Gait(Version2).py
   python Step4/Step4Horse's-Speed(Version2).py
   ```
3. Check output directories for processed files and plots

## Output Structure

```
Path to save/
├── Step1/
│   └── [HorseName]_InVivo.xlsx
├── Step2/
│   ├── [HorseName]_InVivoGait.xlsx
│   └── Gait-Plots/
│       └── [HorseName]/
│           └── [HorseName]_[SheetName]_gait_analysis.png
└── Step4/
    ├── [HorseName]_InVivoGaitHorseSpeed.xlsx
    └── Horse-Speed-Plots/
        └── [HorseName]/
            ├── [HorseName]_[SheetName]_gait_test_analysis.png
            └── [HorseName]_[SheetName]_speed_comparison.png
```

## License

This project is licensed under the MIT License - see the LICENSE file for details. 
