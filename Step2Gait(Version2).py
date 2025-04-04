import pandas as pd
import os
import re
import numpy as np
import matplotlib.pyplot as plt
from openpyxl import load_workbook
from zipfile import BadZipFile
import seaborn as sns
from datetime import datetime
import logging
from tqdm import tqdm
from typing import Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('gait_processing.log'),
        logging.StreamHandler()
    ]
)

# Configuration
CONFIG = {
    'input_base': r"C:\Users\rahmanpanahh\OneDrive - The University of Melbourne\AAA  2024 START UP!\Paper 6\Data\Path to save",  # Where Step1 output is
    'output_base': r"C:\Users\rahmanpanahh\OneDrive - The University of Melbourne\AAA  2024 START UP!\Paper 6\Data\Path to save\Step2",  # Where Step2 output will go
    'plot_settings': {
        'figsize': (10, 8),
        'dpi': 300,
        'font_family': 'Times New Roman',
        'font_sizes': {
            'title': 14,
            'labels': 12,
            'legend': 10
        }
    }
}

# Set academic-style plotting parameters
sns.set_style("whitegrid")
plt.rcParams['font.family'] = CONFIG['plot_settings']['font_family']
plt.rcParams['axes.grid'] = True
plt.rcParams['grid.alpha'] = 0.3
plt.rcParams['axes.labelsize'] = CONFIG['plot_settings']['font_sizes']['labels']
plt.rcParams['axes.titlesize'] = CONFIG['plot_settings']['font_sizes']['title']
plt.rcParams['axes.titleweight'] = 'bold'
plt.rcParams['axes.titlepad'] = 20

# === PATH SETUP ===
input_dir = CONFIG['input_base']
output_dir = CONFIG['output_base']
os.makedirs(output_dir, exist_ok=True)

# Global test counter for all files and sheets
test_counter = 1

# === GAIT LABEL RULES ===
def extract_gait_from_note(note):
    if not isinstance(note, str):
        return 'Unclear'
    note = note.lower()
    note = re.sub(r'[^a-z0-9\s/]+', '', note)

    walk_terms = {'stop', 'stopright', 'sytop', 'walking', 'walk'}
    trot_terms = {'trot', 'trotting', 't10', 't10 l', 't/', '2t', 'tw', 'trotthing', 'trotimng', 't', '-t', '- t'}
    canter_terms = {'lc', 'rc', 'canter'}
    gallop_terms = {'gallop', 'galloping'}

    for term in walk_terms:
        if term in note:
            return 'Walk'
    for term in trot_terms:
        if term in note:
            return 'Trot'
    for term in canter_terms:
        if term in note:
            return 'Canter'
    for term in gallop_terms:
        if term in note:
            return 'Gallop'

    return 'Unclear'

def infer_gait_from_speed(treadmill_speed):
    try:
        speed = float(treadmill_speed)

        if speed <= 2.0:
            return 'Walk'
        elif 2.0 < speed <= 5:
            return 'Trot'
        elif 5 < speed <= 10.0:
            return 'Canter'
        elif 10.0 < speed <= 16.0:
            return 'Gallop'
        else:
            return 'Walk'
    except:
        return 'Walk'

def extract_test_number(note: str) -> Optional[int]:
    """
    Extract test number from note text.
    
    Args:
        note: Text containing test information
        
    Returns:
        Extracted test number or None if not found
    """
    try:
        if not isinstance(note, str):
            if pd.isna(note):
                return None
            note = str(note)
        
        note = note.lower().strip()
        
        # Look for test number patterns
        patterns = [
            r'test\s*[:#]?\s*(\d+)',  # test: 1, test#1, test 1
            r't\s*[:#]?\s*(\d+)',     # t: 1, t#1, t 1
            r'(\d+)\s*st\s*test',     # 1st test
            r'(\d+)\s*nd\s*test',     # 2nd test
            r'(\d+)\s*rd\s*test',     # 3rd test
            r'(\d+)\s*th\s*test'      # 4th test
        ]
        
        for pattern in patterns:
            match = re.search(pattern, note)
            if match:
                return int(match.group(1))
        
        # If no explicit test number found, look for numbers that might be test numbers
        numbers = re.findall(r'\b\d+\b', note)
        for num in numbers:
            num = int(num)
            if 1 <= num <= 10:  # Assuming test numbers are between 1 and 10
                return num
        
        return None
        
    except Exception as e:
        logging.warning(f"Error extracting test number from note: {note}, Error: {str(e)}")
        return None

def extract_sensor_status(note: str) -> str:
    """
    Extract sensor status from note text.
    
    Args:
        note: Text containing sensor status information
        
    Returns:
        Sensor status (e.g., 'OK', 'Faulty', 'Unclear')
    """
    try:
        if not isinstance(note, str):
            if pd.isna(note):
                return 'Unclear'
            note = str(note)
        
        note = note.lower().strip()
        
        # Define status keywords
        status_keywords = {
            'ok': ['ok', 'good', 'working', 'fine'],
            'faulty': ['fault', 'faulty', 'bad', 'not working', 'broken'],
            'unclear': ['unclear', 'unknown', 'check', 'verify']
        }
        
        # Check for status keywords
        for status, keywords in status_keywords.items():
            if any(keyword in note for keyword in keywords):
                return status.capitalize()
        
        return 'Unclear'
        
    except Exception as e:
        logging.warning(f"Error extracting sensor status from note: {note}, Error: {str(e)}")
        return 'Unclear'

# === APPLY GAIT LOGIC TO SEGMENTS ===
def classify_gait(df, test_counter, horse_name):
    # Initialize arrays for results
    gait_labels = ['Unclear'] * len(df)
    label_sources = ['Unclear'] * len(df)
    test_numbers = [None] * len(df)
    horse_names = [horse_name] * len(df)

    # Find segments (where time resets to 0)
    segment_indices = df.index[df['Time'] == 0].tolist()
    segment_indices.append(df.index[-1] + 1)

    # Process each segment
    for start, end in zip(segment_indices[:-1], segment_indices[1:]):
        segment = df.loc[start:end - 1]
        for idx, row in segment.iterrows():
            # Try to determine gait from notes first
            note = row.get('Raw Extracted Treadmill Speed', '')
            treadmill_speed = row.get('Treadmill Speed', np.nan)

            label_from_note = extract_gait_from_note(note)
            label_from_speed = infer_gait_from_speed(treadmill_speed)

            # Priority: Notes over Speed
            if label_from_note != 'Unclear':
                gait_labels[idx] = label_from_note
                label_sources[idx] = 'Note'
            elif label_from_speed:
                gait_labels[idx] = label_from_speed
                label_sources[idx] = 'Speed'

            test_numbers[idx] = test_counter
        test_counter += 1

    df['Gait Type'] = gait_labels
    df['Label Source'] = label_sources
    df['Test Number'] = test_numbers
    df['Horse Name'] = horse_names
    return df, test_counter

# === PLOTTING FUNCTION ===
def plot_gait(df, file_name, sheet_name):
    """
    Create publication-quality gait analysis plots.
    
    Args:
        df (pd.DataFrame): Data containing gait classifications
        file_name (str): Name of the Excel file
        sheet_name (str): Name of the sheet being processed
    """
    try:
        if 'Gait Type' in df.columns and 'Test Number' in df.columns:
            # Extract horse name from filename (remove _InVivo.xlsx)
            horse_name = file_name.replace('_InVivo.xlsx', '')
            logging.info(f"Creating plot for horse: {horse_name}, sheet: {sheet_name}")
            
            # Create figure with three subplots
            fig, axs = plt.subplots(3, 1, figsize=(10, 12), 
                                  sharex=True, 
                                  gridspec_kw={'height_ratios': [3, 1, 1]})
            
            # Set style for academic publication
            sns.set_style("whitegrid")
            
            # Color scheme for different gaits (colorblind-friendly)
            colors = {
                'Walk': '#2ecc71',    # Green
                'Trot': '#3498db',    # Blue
                'Canter': '#e67e22',  # Orange
                'Gallop': '#e74c3c',  # Red
                'Unclear': '#95a5a6'  # Gray
            }

            # Define the order of gaits (from bottom to top)
            gait_order = ['Walk', 'Trot', 'Canter', 'Gallop', 'Unclear']
            
            # Create a mapping of gait to y-position
            y_positions = {gait: i for i, gait in enumerate(gait_order)}

            # Plot gaits with improved markers and colors
            row_indices = df.index
            gaits = df['Gait Type']

            # Top subplot - Gait Classification
            for gait in gait_order:
                mask = (gaits == gait)
                if any(mask):  # Only plot if this gait exists in the data
                    axs[0].scatter(row_indices[mask], 
                                 [y_positions[gait]]*sum(mask), 
                                 label=gait, 
                                 color=colors.get(gait, 'black'), 
                                 s=30,  # Larger markers
                                 alpha=0.7)  # Some transparency

            # Add gait transitions (only for gait plot)
            transitions = df['Gait Type'].ne(df['Gait Type'].shift())
            transition_indices = df.index[transitions].tolist()
            for x in transition_indices:
                axs[0].axvline(x=x, color='gray', linestyle='--', 
                             linewidth=0.5, alpha=0.3)

            # Customize top subplot
            axs[0].set_title(f"Gait Analysis: {horse_name}\n{sheet_name}", 
                           fontsize=14, fontweight='bold', pad=20)
            axs[0].set_ylabel("Gait Type", fontsize=12, fontweight='bold')
            axs[0].set_yticks(range(len(gait_order)))
            axs[0].set_yticklabels(gait_order)
            axs[0].legend(title="Gaits", bbox_to_anchor=(1.05, 1), 
                         loc='upper left', frameon=True)
            axs[0].grid(True, linestyle='--', alpha=0.3)
            axs[0].tick_params(labelsize=10)

            # Middle subplot - Test Numbers
            axs[1].scatter(row_indices, df['Test Number'], 
                         color='#8e44ad',  # Purple
                         s=20, 
                         alpha=0.7,
                         label='Test Number')

            # Customize middle subplot
            axs[1].set_ylabel("Test Number", fontsize=12, fontweight='bold')
            axs[1].tick_params(labelsize=10)
            axs[1].grid(True, linestyle='--', alpha=0.3)
            axs[1].yaxis.set_major_locator(plt.MaxNLocator(integer=True))

            # Bottom subplot - Treadmill Speed
            axs[2].plot(row_indices, df['Treadmill Speed'], 
                       color='#2c3e50',  # Dark blue
                       linewidth=1.5,
                       alpha=0.8)

            # Customize bottom subplot
            axs[2].set_ylabel("Treadmill Speed (m/s)", fontsize=12, fontweight='bold')
            axs[2].set_xlabel("Observation Number", fontsize=12, fontweight='bold')
            axs[2].tick_params(labelsize=10)
            axs[2].grid(True, linestyle='--', alpha=0.3)

            # Adjust layout with more space for legend
            plt.subplots_adjust(right=0.85, hspace=0.2)
            
            # Add box around the plots
            for ax in axs:
                ax.spines['top'].set_visible(True)
                ax.spines['right'].set_visible(True)
                ax.spines['bottom'].set_visible(True)
                ax.spines['left'].set_visible(True)
                ax.spines['top'].set_linewidth(0.5)
                ax.spines['right'].set_linewidth(0.5)
                ax.spines['bottom'].set_linewidth(0.5)
                ax.spines['left'].set_linewidth(0.5)
            
            # Create organized directory structure within the output directory
            horse_plot_dir = os.path.join(CONFIG['output_base'], "Gait-Plots", horse_name)
            os.makedirs(horse_plot_dir, exist_ok=True)
            logging.info(f"Created directory: {horse_plot_dir}")
            
            # Save plot with clear naming
            plot_path = os.path.join(horse_plot_dir, 
                                   f"{horse_name}_{sheet_name}_gait_analysis.png")
            logging.info(f"Saving plot to: {plot_path}")
            plt.savefig(plot_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            logging.info(f"Successfully created and saved plot: {plot_path}")
            
    except Exception as e:
        logging.error(f"Failed to plot {file_name} - {sheet_name}: {e}")
        plt.close()  # Ensure figure is closed even if error occurs

def analyze_gait(time_series, strain_data, treadmill_speed):
    """
    Analyze gait patterns from strain data.
    
    Args:
        time_series (pd.Series): Time data
        strain_data (pd.DataFrame): Strain measurements (3 channels)
        treadmill_speed (pd.Series): Treadmill speed data
        
    Returns:
        dict: Gait analysis results
    """
    # TODO: Implement gait analysis logic
    pass

def create_gait_plot(time_series, strain_data, gait_results, folder_name, sheet_name, save_path):
    """
    Create and save publication-quality gait analysis plot.
    
    Args:
        time_series (pd.Series): Time data
        strain_data (pd.DataFrame): Strain measurements
        gait_results (dict): Results from gait analysis
        folder_name (str): Name of the horse folder
        sheet_name (str): Name of the sheet
        save_path (str): Path to save the plot
    """
    plt.figure(figsize=CONFIG['plot_settings']['figsize'])
    
    # TODO: Implement plotting logic
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=CONFIG['plot_settings']['dpi'], bbox_inches='tight')
    plt.close()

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

def process_sheet(df: pd.DataFrame, sheet_name: str, writer: pd.ExcelWriter, file_name: str) -> None:
    """
    Process a single sheet from an Excel file.
    
    Args:
        df: DataFrame containing the sheet data
        sheet_name: Name of the sheet being processed
        writer: Excel writer object
        file_name: Name of the Excel file
    """
    global test_counter  # Declare global at the start of the function
    try:
        # Find first numeric row
        numeric_rows = df.iloc[:, 0].apply(lambda x: isinstance(x, (int, float)) and not pd.isna(x))
        
        if numeric_rows.iloc[0]:
            first_valid_row = 0
        else:
            first_valid_row = numeric_rows.idxmax()
        
        df = df.iloc[first_valid_row:].reset_index(drop=True)
        
        if first_valid_row > 0:
            logging.info(f"Skipped {first_valid_row} header rows in sheet: {sheet_name}")
        
        # Convert columns to numeric, replacing errors with NaN
        for col in range(4):
            df.iloc[:, col] = pd.to_numeric(df.iloc[:, col], errors='coerce')
        
        validate_data(df)
        
        # Initialize arrays for results (exactly like old code)
        gait_labels = ['Unclear'] * len(df)
        label_sources = ['Unclear'] * len(df)
        test_numbers = [None] * len(df)
        horse_name = file_name.replace('_InVivo.xlsx', '')

        # Find segments (where time resets to 0)
        segment_indices = df.index[df.iloc[:, 0] == 0].tolist()
        segment_indices.append(len(df))

        # Process each segment (exactly like old code)
        for start, end in zip(segment_indices[:-1], segment_indices[1:]):
            segment = df.iloc[start:end]
            for idx in range(start, end):
                # Get note and speed from the appropriate columns
                note = str(df.iloc[idx, 5]) if df.shape[1] > 5 else ''
                treadmill_speed = df.iloc[idx, 4] if df.shape[1] > 4 else np.nan

                # Try to determine gait from notes first
                label_from_note = extract_gait_from_note(note)
                label_from_speed = infer_gait_from_speed(treadmill_speed)

                # Priority: Notes over Speed (exactly like old code)
                if label_from_note != 'Unclear':
                    gait_labels[idx] = label_from_note
                    label_sources[idx] = 'Note'
                elif label_from_speed:
                    gait_labels[idx] = label_from_speed
                    label_sources[idx] = 'Speed'

                test_numbers[idx] = test_counter
            test_counter += 1

        # Create result DataFrame
        result_df = pd.DataFrame({
            'Time': df.iloc[:, 0],
            'Strain 1': df.iloc[:, 1],
            'Strain 2': df.iloc[:, 2],
            'Strain 3': df.iloc[:, 3],
            'Treadmill Speed': df.iloc[:, 4] if df.shape[1] > 4 else np.nan,
            'Raw Extracted Treadmill Speed': df.iloc[:, 5] if df.shape[1] > 5 else np.nan,
            "Horse's Speed": np.nan,
            'Test Number': test_numbers,
            'Gait Type': gait_labels,
            'Label Source': label_sources,
            'Horse Name': horse_name
        })
        
        # Save results
        result_df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        # Create and save plot
        plot_gait(result_df, file_name, sheet_name)
        
        logging.info(f"Successfully processed sheet: {sheet_name}")
        
    except Exception as e:
        logging.error(f"Error processing sheet {sheet_name}: {str(e)}")
        error_df = pd.DataFrame({
            'File': [file_name],
            'Sheet': [sheet_name],
            'Error': [str(e)],
            'Timestamp': [datetime.now()]
        })
        try:
            if 'Errors' in writer.book.sheetnames:
                existing_errors = pd.read_excel(writer.path, sheet_name='Errors')
                error_df = pd.concat([existing_errors, error_df], ignore_index=True)
            error_df.to_excel(writer, sheet_name='Errors', index=False)
        except:
            logging.error(f"Could not save error information for sheet {sheet_name}")
            pass

def process_excel_file(file_path: str) -> None:
    """
    Process a single Excel file and all its sheets.
    
    Args:
        file_path: Path to the Excel file
    """
    try:
        filename = os.path.basename(file_path)
        folder_name = filename.replace('_InVivo.xlsx', '')
        
        logging.info(f"\nProcessing Horse: {folder_name}")
        
        # Create output filename by adding 'Gait' before the extension
        output_filename = os.path.splitext(filename)[0] + 'Gait' + os.path.splitext(filename)[1]
        save_excel_path = os.path.join(output_dir, output_filename)
        
        # Create plot directory for this horse
        gait_plot_dir = os.path.join(output_dir, "Gait-Plots", folder_name)
        os.makedirs(gait_plot_dir, exist_ok=True)
        
        # Read all sheets from the Excel file
        try:
            if filename.lower().endswith('.xls'):
                xls = pd.ExcelFile(file_path, engine='xlrd')
            elif filename.lower().endswith('.xlsx'):
                xls = pd.ExcelFile(file_path, engine='openpyxl')
            else:
                raise ValueError(f"Unsupported file format: {filename}")
        except Exception as excel_error:
            logging.error(f"Failed to read {filename}. Error: {str(excel_error)}")
            return
        
        # Process each sheet
        with pd.ExcelWriter(save_excel_path, engine='openpyxl') as writer:
            for sheet_name in tqdm(xls.sheet_names, desc=f"Processing sheets for {folder_name}"):
                try:
                    df = xls.parse(sheet_name)
                    process_sheet(df, sheet_name, writer, filename)
                except Exception as sheet_error:
                    logging.error(f"Failed to process sheet {sheet_name}: {str(sheet_error)}")
                    continue
        
        logging.info(f"Completed processing {filename}")
        
    except Exception as e:
        logging.error(f"Error processing file {filename}: {str(e)}")

def main() -> None:
    """Main function to process horse data files one at a time."""
    logging.info("Starting Step 2: Gait Analysis...")
    
    # Check input directory
    if not os.path.exists(input_dir):
        logging.error(f"Input directory does not exist: {input_dir}")
        return
    
    # Check output directory
    try:
        os.makedirs(output_dir, exist_ok=True)
        logging.info(f"Output directory: {output_dir}")
        
        # Create Gait-Plots directory
        plots_dir = os.path.join(output_dir, "Gait-Plots")
        os.makedirs(plots_dir, exist_ok=True)
        logging.info(f"Plots directory: {plots_dir}")
    except Exception as e:
        logging.error(f"Failed to create output directories: {e}")
        return
    
    # Get list of files to process
    excel_files = [f for f in os.listdir(input_dir) if f.endswith('_InVivo.xlsx')]
    total_files = len(excel_files)
    
    logging.info(f"Found {total_files} files to process")
    
    # Process each file
    for i, filename in enumerate(excel_files, 1):
        file_path = os.path.join(input_dir, filename)
        logging.info(f"\nProcessing file {i}/{total_files}: {filename}")
        process_excel_file(file_path)
        logging.info(f"Completed file {i}/{total_files}")
    
    logging.info("\nStep 2 Complete: Gait analysis completed and saved with plots.")

if __name__ == "__main__":
    main()
