import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import logging
from datetime import datetime
from tqdm import tqdm

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('horse_speed_processing.log'),
        logging.StreamHandler()
    ]
)

# Configuration
CONFIG = {
    'input_base': r"C:\Users\rahmanpanahh\OneDrive - The University of Melbourne\AAA  2024 START UP!\Paper 6\Data\Path to save\Step2",  # Where Step2 output is
    'output_base': r"C:\Users\rahmanpanahh\OneDrive - The University of Melbourne\AAA  2024 START UP!\Paper 6\Data\Path to save\Step4",  # Where Step4 output will go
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

def calculate_horse_speed(df):
    """
    Calculate horse's speed using biologically plausible response model.
    
    Args:
        df (pd.DataFrame): DataFrame containing treadmill speed
        
    Returns:
        pd.Series: Calculated horse's speed
    """
    # Get treadmill speed series and store its index
    treadmill_speed = df['Treadmill Speed']
    original_index = treadmill_speed.index
    
    # Parameters for the response model
    delay_seconds = 1.0  # seconds
    tau = 1.5  # time constant for smoothness (seconds)
    sampling_rate = 100  # samples per second
    
    # Calculate model parameters
    delay_samples = int(delay_seconds * sampling_rate)
    alpha = 1 - np.exp(-1 / (tau * sampling_rate))
    
    # Prepare data
    treadmill_speed = treadmill_speed.ffill().values
    horse_speed = np.zeros_like(treadmill_speed)
    
    # Calculate horse speed using first-order response model
    for t in range(1, len(treadmill_speed)):
        if t < delay_samples:
            horse_speed[t] = horse_speed[t - 1]
        else:
            target = treadmill_speed[t - delay_samples]
            horse_speed[t] = horse_speed[t - 1] + alpha * (target - horse_speed[t - 1])
    
    # Return with original index
    return pd.Series(horse_speed, index=original_index)

def plot_horse_speed(df, file_name, sheet_name):
    """
    Create publication-quality horse speed analysis plots.
    
    Args:
        df (pd.DataFrame): Data containing horse speed calculations
        file_name (str): Name of the Excel file
        sheet_name (str): Name of the sheet being processed
    """
    try:
        if 'Horse\'s Speed' in df.columns:
            # Extract horse name from filename (remove _InVivoGait.xlsx)
            horse_name = file_name.replace('_InVivoGait.xlsx', '')
            logging.info(f"Creating plot for horse: {horse_name}, sheet: {sheet_name}")
            
            # Create figure with two subplots for gait and test number
            fig1, axs = plt.subplots(2, 1, figsize=(10, 8), 
                                  sharex=True, 
                                  gridspec_kw={'height_ratios': [3, 1]})
            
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
            axs[0].set_title(f"Horse Speed Analysis: {horse_name}\n{sheet_name}", 
                           fontsize=14, fontweight='bold', pad=20)
            axs[0].set_ylabel("Gait Type", fontsize=12, fontweight='bold')
            axs[0].set_yticks(range(len(gait_order)))
            axs[0].set_yticklabels(gait_order)
            axs[0].legend(title="Gaits", bbox_to_anchor=(1.05, 1), 
                         loc='upper left', frameon=True)
            axs[0].grid(True, linestyle='--', alpha=0.3)
            axs[0].tick_params(labelsize=10)

            # Bottom subplot - Test Numbers
            axs[1].scatter(row_indices, df['Test Number'], 
                         color='#8e44ad',  # Purple
                         s=20, 
                         alpha=0.7,
                         label='Test Number')

            # Customize bottom subplot
            axs[1].set_ylabel("Test Number", fontsize=12, fontweight='bold')
            axs[1].set_xlabel("Observation Number", fontsize=12, fontweight='bold')
            axs[1].tick_params(labelsize=10)
            axs[1].grid(True, linestyle='--', alpha=0.3)
            axs[1].yaxis.set_major_locator(plt.MaxNLocator(integer=True))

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
            horse_plot_dir = os.path.join(CONFIG['output_base'], "Horse-Speed-Plots", horse_name)
            os.makedirs(horse_plot_dir, exist_ok=True)
            logging.info(f"Created directory: {horse_plot_dir}")
            
            # Save first plot (gait and test number)
            plot_path1 = os.path.join(horse_plot_dir, 
                                    f"{horse_name}_{sheet_name}_gait_test_analysis.png")
            logging.info(f"Saving first plot to: {plot_path1}")
            plt.savefig(plot_path1, dpi=300, bbox_inches='tight')
            plt.close()
            
            # Create second figure for speed comparison
            fig2, ax = plt.subplots(figsize=(10, 6))
            
            # Plot speed comparison
            ax.plot(row_indices, df['Treadmill Speed'], 
                   color='#2c3e50',  # Dark blue
                   linewidth=1.5,
                   alpha=0.8,
                   label='Treadmill Speed')
            
            ax.plot(row_indices, df['Horse\'s Speed'], 
                   color='#e74c3c',  # Red
                   linewidth=1.5,
                   alpha=0.8,
                   label='Horse\'s Speed')

            # Customize speed plot
            ax.set_title(f"Speed Comparison: {horse_name}\n{sheet_name}", 
                        fontsize=14, fontweight='bold', pad=20)
            ax.set_ylabel("Speed (m/s)", fontsize=12, fontweight='bold')
            ax.set_xlabel("Observation Number", fontsize=12, fontweight='bold')
            ax.tick_params(labelsize=10)
            ax.grid(True, linestyle='--', alpha=0.3)
            ax.legend()
            
            # Add box around the plot
            ax.spines['top'].set_visible(True)
            ax.spines['right'].set_visible(True)
            ax.spines['bottom'].set_visible(True)
            ax.spines['left'].set_visible(True)
            ax.spines['top'].set_linewidth(0.5)
            ax.spines['right'].set_linewidth(0.5)
            ax.spines['bottom'].set_linewidth(0.5)
            ax.spines['left'].set_linewidth(0.5)
            
            # Save second plot (speed comparison)
            plot_path2 = os.path.join(horse_plot_dir, 
                                    f"{horse_name}_{sheet_name}_speed_comparison.png")
            logging.info(f"Saving second plot to: {plot_path2}")
            plt.savefig(plot_path2, dpi=300, bbox_inches='tight')
            plt.close()
            
            logging.info(f"Successfully created and saved plots for {horse_name} - {sheet_name}")
            
    except Exception as e:
        logging.error(f"Failed to plot {file_name} - {sheet_name}: {e}")
        plt.close()  # Ensure figure is closed even if error occurs

def process_sheet(df: pd.DataFrame, sheet_name: str, writer: pd.ExcelWriter, file_name: str) -> None:
    """
    Process a single sheet from an Excel file.
    
    Args:
        df: DataFrame containing the sheet data
        sheet_name: Name of the sheet being processed
        writer: Excel writer object
        file_name: Name of the Excel file
    """
    try:
        # Calculate horse's speed
        df['Horse\'s Speed'] = calculate_horse_speed(df)
        
        # Save results
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        # Create and save plot
        plot_horse_speed(df, file_name, sheet_name)
        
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
        folder_name = filename.replace('_InVivoGait.xlsx', '')
        
        logging.info(f"\nProcessing Horse: {folder_name}")
        
        # Create output filename by adding 'HorseSpeed' before the extension
        output_filename = os.path.splitext(filename)[0] + 'HorseSpeed' + os.path.splitext(filename)[1]
        save_excel_path = os.path.join(output_dir, output_filename)
        
        # Create plot directory for this horse
        horse_speed_plot_dir = os.path.join(output_dir, "Horse-Speed-Plots", folder_name)
        os.makedirs(horse_speed_plot_dir, exist_ok=True)
        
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
    logging.info("Starting Step 4: Horse Speed Analysis...")
    
    # Check input directory
    if not os.path.exists(input_dir):
        logging.error(f"Input directory does not exist: {input_dir}")
        return
    
    # Check output directory
    try:
        os.makedirs(output_dir, exist_ok=True)
        logging.info(f"Output directory: {output_dir}")
        
        # Create Horse-Speed-Plots directory
        plots_dir = os.path.join(output_dir, "Horse-Speed-Plots")
        os.makedirs(plots_dir, exist_ok=True)
        logging.info(f"Plots directory: {plots_dir}")
    except Exception as e:
        logging.error(f"Failed to create output directories: {e}")
        return
    
    # Get list of files to process
    excel_files = [f for f in os.listdir(input_dir) if f.endswith('_InVivoGait.xlsx')]
    total_files = len(excel_files)
    
    logging.info(f"Found {total_files} files to process")
    
    # Process each file
    for i, filename in enumerate(excel_files, 1):
        file_path = os.path.join(input_dir, filename)
        logging.info(f"\nProcessing file {i}/{total_files}: {filename}")
        process_excel_file(file_path)
        logging.info(f"Completed file {i}/{total_files}")
    
    logging.info("\nStep 4 Complete: Horse speed analysis completed and saved with plots.")

if __name__ == "__main__":
    main()
