# Re-import necessary libraries after kernel reset
import matplotlib.pyplot as plt
import matplotlib.patches as patches

fig, ax = plt.subplots(figsize=(11, 6.5))
ax.axis('off')

def add_block(x, y, w, h, label, color):
    rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=color, ec="black", lw=1.3)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h/2, label, ha='center', va='center', fontsize=9, weight='bold', wrap=True)

# Input: In-vivo sequence prediction
add_block(0.3, 4.5, 2.3, 1.0, "Input: In-Vivo Time-Series Data\n(Treadmill Speed, Horse Speed, Gait, etc.)", "#cfe2f3")

# Full sequence model
add_block(3.2, 4.5, 2.3, 1.0, "Primary Model\n(LSTM/TCN + Metadata + Images)", "#fff2cc")

# Mid-stance detection
add_block(3.2, 2.9, 2.3, 0.9, "Mid-Stance Frame Detection\n(e.g., from Stride Events)", "#d5f5e3")

# Ex-vivo anchor
add_block(3.2, 1.4, 2.3, 0.9, "Ex-Vivo Reference Strain\n(Mid-Stance Under Axial Load)", "#fdebd0")

# Comparison / Constraint
add_block(6.1, 3.2, 2.3, 1.2, "Auxiliary Constraint:\nCompare Mid-Stance Prediction\nwith Ex-Vivo Ground Truth", "#ffe599")

# Output
add_block(9.2, 4.5, 2.3, 1.0, "Output:\nFull Predicted Strain Sequence", "#ead1dc")

# Arrows
def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", lw=1.6, color='gray'))

arrow(2.6, 5.0, 3.2, 5.0)  # Input to model
arrow(5.5, 5.0, 9.2, 5.0)  # Model to output
arrow(5.5, 5.0, 6.1, 4.3)  # Model to constraint
arrow(5.5, 3.3, 6.1, 3.5)  # Midstance detect to constraint
arrow(5.5, 1.9, 6.1, 3.0)  # Ex-vivo anchor to constraint

# Title
ax.text(0.3, 6.4, "Methodology: Biomechanical Checkpoint Integration Using Mid-Stance Anchor", fontsize=12, weight='bold')

# Save figure
img_path = "Biomechanical_Checkpoint_Methodology_Diagram.png"
plt.savefig(img_path, dpi=300, bbox_inches='tight')
plt.show()
