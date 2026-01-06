import pandas as pd
import os
import re
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from openpyxl import Workbook
import logging
from tqdm import tqdm
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('treadmill_processing.log'),
        logging.StreamHandler()
    ]
)

@dataclass
class PlotSettings:
    """Configuration for plot settings."""
    figsize: Tuple[float, float] = (12, 6)
    dpi: int = 300
    font_family: str = 'Times New Roman'
    font_sizes: Dict[str, int] = None

    def __post_init__(self):
        if self.font_sizes is None:
            self.font_sizes = {
                'title': 14,
                'labels': 12,
                'legend': 10
            }

# Configuration
CONFIG = {
    'input_base': r"C:\Users\rahmanpanahh\OneDrive - The University of Melbourne\AAA  2024 START UP!\Paper 6\Data\In-Vivo",
    'output_base': r"C:\Users\rahmanpanahh\OneDrive - The University of Melbourne\AAA  2024 START UP!\Paper 6\Data\Path to save",
    'plot_settings': PlotSettings()
}

# === PATH SETUP ===
input_dir = CONFIG['input_base']
output_dir = CONFIG['output_base']
os.makedirs(output_dir, exist_ok=True)

# Set academic-style plotting parameters
sns.set_style("whitegrid")
sns.set_context("paper", font_scale=1.2)
plt.rcParams['font.family'] = CONFIG['plot_settings'].font_family
plt.rcParams['axes.grid'] = True
plt.rcParams['grid.alpha'] = 0.3
plt.rcParams['axes.labelsize'] = CONFIG['plot_settings'].font_sizes['labels']
plt.rcParams['axes.titlesize'] = CONFIG['plot_settings'].font_sizes['title']
plt.rcParams['axes.titleweight'] = 'bold'
plt.rcParams['axes.titlepad'] = 20

def validate_data(df: pd.DataFrame) -> None:
    """
    Validate input data structure and quality.
    
    Args:
        df: Input DataFrame to validate
        
    Raises:
        ValueError: If data structure is invalid
    """
    if df.empty:
        raise ValueError("Empty DataFrame")
    if df.shape[1] < 4:
        raise ValueError(f"Expected at least 4 columns, got {df.shape[1]}")
    
    critical_cols = [0, 1, 2, 3]  # Time and strain columns
    for col in critical_cols:
        missing_count = df.iloc[:, col].isna().sum()
        if missing_count > len(df) * 0.5:
            raise ValueError(f"Too many missing values in column {col}: {missing_count} missing out of {len(df)}")

def extract_speed(value: Union[str, float, int]) -> Optional[float]:
    """
    Extract treadmill speed values from text notes using sophisticated pattern matching.
    
    Args:
        value: Text containing speed information from notes
        
    Returns:
        Extracted treadmill speed value in m/s, or None if not found
    """
    value = str(value).lower().strip()
    
    # First try to find speed after colon or hyphen
    colon_match = re.search(r'speed\s*[:\-]?\s*(\d+(\.\d+)?)', value)
    if colon_match:
        return float(colon_match.group(1))
    
    # Then look for numbers that might be speeds
    matches = re.finditer(r'(\d+(\.\d+)?)', value)
    for match in matches:
        number = float(match.group(1))
        start, end = match.span()
        
        # Check if number is followed by m/s or /s
        after = value[end:end+5]
        if re.search(r'\s*(m|/|\\)?\s*s', after):
            return number
        
        # Check surrounding context
        surrounding = value[max(0, start-5):min(len(value), end+5)]
        # If number is less than 30 and not near 'kg', it's likely a speed
        if 'kg' not in surrounding and number < 30:
            return number
    
    return None

def build_segmented_speed_signal(time_series: pd.Series, raw_speed_series: pd.Series) -> np.ndarray:
    """
    Construct a continuous treadmill speed signal across segments.
    
    Args:
        time_series: Time series data
        raw_speed_series: Raw speed values
        
    Returns:
        Continuous speed signal
    """
    speed_signal = np.zeros(len(time_series))
    reset_indices = [0] + list(time_series[time_series == 0].index[1:]) + [len(time_series)]
    
    for i in range(len(reset_indices) - 1):
        seg_start = reset_indices[i]
        seg_end = reset_indices[i + 1]
        segment = raw_speed_series.iloc[seg_start:seg_end].reset_index(drop=True)
        segment_speed_signal = np.zeros(len(segment))
        
        speed_changes = [(idx, val) for idx, val in segment.items() if pd.notna(val)]
        if speed_changes:
            first_idx, first_speed = speed_changes[0]
            if first_idx > 0:
                segment_speed_signal[:first_idx] = np.linspace(0, first_speed, first_idx)
            
            for j in range(len(speed_changes)):
                start_idx = speed_changes[j][0]
                end_idx = speed_changes[j+1][0] if j+1 < len(speed_changes) else len(segment)
                segment_speed_signal[start_idx:end_idx] = speed_changes[j][1]
        
        speed_signal[seg_start:seg_end] = segment_speed_signal
    
    return speed_signal

def create_speed_plot(treadmill_speed: pd.Series, folder_name: str, sheet_name: str, save_path: str) -> None:
    """
    Create and save a publication-quality speed plot.
    
    Args:
        treadmill_speed: Treadmill speed data
        folder_name: Name of the horse folder
        sheet_name: Name of the sheet
        save_path: Path to save the plot
    """
    plt.figure(figsize=CONFIG['plot_settings'].figsize)
    
    plt.plot(treadmill_speed.index, treadmill_speed, 
             color='navy', linewidth=2.5, label='Treadmill Speed')
    
    speed_changes = treadmill_speed[treadmill_speed.diff() != 0]
    plt.scatter(speed_changes.index, speed_changes, 
                color='red', s=50, label='Speed Changes')
    
    plt.title(f"Treadmill Speed Signal\n{folder_name} - {sheet_name}", 
              fontsize=CONFIG['plot_settings'].font_sizes['title'], 
              fontweight='bold', pad=20)
    plt.xlabel("Observation Number", fontsize=CONFIG['plot_settings'].font_sizes['labels'])
    plt.ylabel("Speed (m/s)", fontsize=CONFIG['plot_settings'].font_sizes['labels'])
    
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(fontsize=CONFIG['plot_settings'].font_sizes['legend'], loc='upper right')
    
    stats_text = f"Mean: {treadmill_speed.mean():.2f} m/s\n"
    stats_text += f"Max: {treadmill_speed.max():.2f} m/s\n"
    stats_text += f"Min: {treadmill_speed.min():.2f} m/s"
    plt.text(0.02, 0.98, stats_text, 
             transform=plt.gca().transAxes, 
             verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=CONFIG['plot_settings'].dpi, bbox_inches='tight')
    plt.close()

def process_excel_file(file_path: str, folder_name: str, writer: pd.ExcelWriter, speed_plot_dir: str) -> None:
    """
    Process a single Excel file with error handling and validation.
    
    Args:
        file_path: Path to the Excel file
        folder_name: Name of the horse folder
        writer: Excel writer object
        speed_plot_dir: Directory to save speed plots
    """
    try:
        filename = os.path.basename(file_path)
        try:
            # Try to read with appropriate engine based on file extension
            if filename.lower().endswith('.xls'):
                df = pd.read_excel(file_path, sheet_name=0, engine='xlrd')
            elif filename.lower().endswith('.xlsx'):
                df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl')
            else:
                raise ValueError(f"Unsupported file format: {filename}")
        except Exception as excel_error:
            logging.error(f"Failed to read {filename}. Error: {str(excel_error)}")
            raise

        # Find first numeric row
        numeric_rows = df.iloc[:, 0].apply(lambda x: isinstance(x, (int, float)) and not pd.isna(x))
        
        if numeric_rows.iloc[0]:
            first_valid_row = 0
        else:
            first_valid_row = numeric_rows.idxmax()
        
        df = df.iloc[first_valid_row:].reset_index(drop=True)
        
        if first_valid_row > 0:
            logging.info(f"Skipped {first_valid_row} header rows in file: {filename}")
        
        # Convert columns to numeric, replacing errors with NaN
        for col in range(4):
            df.iloc[:, col] = pd.to_numeric(df.iloc[:, col], errors='coerce')
        
        validate_data(df)
        
        time = df.iloc[:, 0].astype(float).reset_index(drop=True)
        strain1 = df.iloc[:, 1].astype(float).reset_index(drop=True)
        strain2 = df.iloc[:, 2].astype(float).reset_index(drop=True)
        strain3 = df.iloc[:, 3].astype(float).reset_index(drop=True)
        
        try:
            raw_notes = df.iloc[:, 5].astype(str).reset_index(drop=True)
        except:
            logging.warning(f"Notes column (column 6) not found in {filename}. Using empty notes.")
            raw_notes = pd.Series([''] * len(time))
        
        raw_speed = raw_notes.apply(extract_speed)
        treadmill_speed = pd.Series(build_segmented_speed_signal(time, raw_speed), 
                                   name="Treadmill_Speed")
        
        result_df = pd.DataFrame({
            'Time': time,
            'Strain 1': strain1,
            'Strain 2': strain2,
            'Strain 3': strain3,
            'Treadmill Speed': treadmill_speed,
            'Raw Extracted Treadmill Speed': raw_speed,
            "Horse's Speed": np.nan,
            'Test Number': np.nan,
            'Gait Type': np.nan,
            'Sensor Status': np.nan
        })
        
        sheet_name = os.path.splitext(filename)[0][:31]
        result_df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        plot_path = os.path.join(speed_plot_dir, f"{sheet_name}_speed.png")
        create_speed_plot(treadmill_speed, folder_name, sheet_name, plot_path)
        
        logging.info(f"Processed and saved {sheet_name}")
        
    except Exception as e:
        logging.error(f"Error in {filename}: {str(e)}")
        error_df = pd.DataFrame({
            'File': [file_path],
            'Error': [str(e)],
            'Timestamp': [datetime.now()]
        })
        try:
            if 'Errors' in writer.book.sheetnames:
                existing_errors = pd.read_excel(writer.path, sheet_name='Errors')
                error_df = pd.concat([existing_errors, error_df], ignore_index=True)
            error_df.to_excel(writer, sheet_name='Errors', index=False)
        except:
            logging.error(f"Could not save error information for {filename}")
            pass

def main() -> None:
    """Main function to process all horse data files."""
    logging.info("Starting Step 1: Extracting Treadmill Speed and Saving Excel Files...")
    
    for folder_name in tqdm(os.listdir(CONFIG['input_base']), desc="Processing horses"):
        folder_path = os.path.join(CONFIG['input_base'], folder_name)
        if not os.path.isdir(folder_path):
            continue
        
        logging.info(f"Processing Horse: {folder_name}")
        save_excel_path = os.path.join(CONFIG['output_base'], f"{folder_name}_InVivo.xlsx")
        speed_plot_dir = os.path.join(output_dir, "Speed-Plots", folder_name)
        os.makedirs(speed_plot_dir, exist_ok=True)
        
        with pd.ExcelWriter(save_excel_path, engine='openpyxl') as writer:
            for filename in os.listdir(folder_path):
                if filename.lower().endswith(('.xls', '.xlsx')):
                    file_path = os.path.join(folder_path, filename)
                    process_excel_file(file_path, folder_name, writer, speed_plot_dir)
        
        logging.info(f"Saved Excel for {folder_name}: {save_excel_path}")
    
    logging.info("Step 1 Complete: Treadmill speed signals extracted and saved with plots.")

if __name__ == "__main__":
    main()
