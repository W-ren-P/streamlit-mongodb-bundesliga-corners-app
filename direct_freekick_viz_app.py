import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import os
import numpy as np # Import numpy for np.select

# --- Configuration ---
# Using absolute path for robustness as per previous discussion,
# or ensure the file is in the script's current working directory when run.
PARQUET_FILE = r'C:\Users\warre\AppData\Local\Programs\Python\Python313\WS - BMD - Bundesliga 2024-25 - all games combined.parquet'

# --- Football Pitch Dimensions (Standardized for 0-100 data) ---
DATA_MAX_X = 100
DATA_MAX_Y = 100

# Function to draw a football pitch (no changes)
def draw_pitch(ax, pitch_length=DATA_MAX_X, pitch_width=DATA_MAX_Y, line_color='grey', line_width=1.5):
    half_pitch_length = pitch_length / 2
    half_pitch_width = pitch_width / 2

    ax.plot([0, pitch_length], [0, 0], color=line_color, linewidth=line_width)
    ax.plot([0, pitch_length], [pitch_width, pitch_width], color=line_color, linewidth=line_width)
    ax.plot([0, 0], [0, pitch_width], color=line_color, linewidth=line_width)
    ax.plot([pitch_length, pitch_length], [0, pitch_width], color=line_color, linewidth=line_width)

    ax.plot([half_pitch_length, half_pitch_length], [0, pitch_width], color=line_color, linewidth=line_width)

    center_circle = patches.Circle((half_pitch_length, half_pitch_width), 9.15,
                                   edgecolor=line_color, facecolor='None', linewidth=line_width)
    ax.add_patch(center_circle)

    # Goal area (6-yard box) - Home
    ax.add_patch(patches.Rectangle((0, (pitch_width/2) - (100 * 5.5/68)/2),
                                    (100 * 5.5/105), (100 * 5.5/68),
                                    edgecolor=line_color, facecolor='None', linewidth=line_width))
    # Goal area (6-yard box) - Away
    ax.add_patch(patches.Rectangle((pitch_length - (100 * 5.5/105), (pitch_width/2) - (100 * 5.5/68)/2),
                                    (100 * 5.5/105), (100 * 5.5/68),
                                    edgecolor=line_color, facecolor='None', linewidth=line_width))

    # Penalty area (18-yard box) - Home
    ax.add_patch(patches.Rectangle((0, (pitch_width/2) - (100 * 16.5/68)/2),
                                    (100 * 16.5/105), (100 * 16.5/68),
                                    edgecolor=line_color, facecolor='None', linewidth=line_width))
    # Penalty area (18-yard box) - Away
    ax.add_patch(patches.Rectangle((pitch_length - (100 * 16.5/105), (pitch_width/2) - (100 * 16.5/68)/2),
                                    (100 * 16.5/105), (100 * 16.5/68),
                                    edgecolor=line_color, facecolor='None', linewidth=line_width))

    # Penalty spots (assuming 11m from goal line)
    ax.plot((100 * 11/105), pitch_width / 2, 'o', color=line_color, markersize=3)
    ax.plot(pitch_length - (100 * 11/105), pitch_width / 2, 'o', color=line_color, markersize=3)

    ax.set_xlim(0, pitch_length)
    ax.set_ylim(0, pitch_width)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off')

# --- Load and Process Data ---
@st.cache_data
def load_and_process_data(file_path):
    if not os.path.exists(file_path):
        st.error(f"Error: The file '{file_path}' was not found. Please ensure it's in the correct directory.")
        return pd.DataFrame()

    try:
        df = pd.read_parquet(file_path)

        # Ensure relevant columns exist and are clean
        boolean_cols = ['DirectFK', 'Blocked']
        for col in boolean_cols:
            if col in df.columns:
                df[col] = df[col].astype(str).str.lower().replace({
                    'true': '1', 'false': '0', '-': '0', '': '0'
                })
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            else:
                st.warning(f"Column '{col}' not found. Adding with default 0.")
                df[col] = 0

        if 'type' in df.columns:
            df['type'] = df['type'].astype(str)
        else:
            st.warning("Column 'type' not found. Direct free kicks will not be categorized correctly.")
            df['type'] = 'Unknown_Type'

        # CHANGED: Added 'goalMouthY' to coord_cols
        coord_cols = ['x', 'y', 'endX', 'endY', 'blockedX', 'blockedY', 'goalMouthY']
        for col in coord_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            else:
                st.warning(f"Coordinate column '{col}' not found. Plots may be affected.")
                df[col] = pd.NA

        # Filter for Direct Free Kicks immediately
        df = df[df['DirectFK'] == 1].copy()

        # Define conditions for fk_outcome_type
        conditions_fk_type = [
            df['type'] == 'Goal',
            df['type'] == 'MissedShots',
            df['type'] == 'ShotOnPost',
            (df['type'] == 'SavedShot') & (df['Blocked'] == 1),
            (df['type'] == 'SavedShot') & (df['Blocked'] != 1)
        ]

        # Define choices for fk_outcome_type corresponding to conditions
        choices_fk_type = ['Goal', 'Off-target', 'Woodwork', 'Blocked', 'Saved']

        # Apply conditions to create 'fk_outcome_type'
        df['fk_outcome_type'] = np.select(conditions_fk_type, choices_fk_type, default='Unknown')


        # --- REVISED AGAIN: Assign 'plotX' and 'plotY' based on fk_outcome_type ---
        # Initialize plotX and plotY with NaN to clearly distinguish unassigned values
        df['plotX'] = np.nan
        df['plotY'] = np.nan

        # Conditions for plotX and plotY assignment
        conditions_plot_coords = [
            # Goal, Off-target, Woodwork: x=100, y=goalMouthY
            (df['fk_outcome_type'] == 'Goal') |
            (df['fk_outcome_type'] == 'Off-target') |
            (df['fk_outcome_type'] == 'Woodwork'),

            # Blocked OR Saved: use blockedX, blockedY for both
            (df['fk_outcome_type'] == 'Blocked') |
            (df['fk_outcome_type'] == 'Saved')
        ]

        # Choices for plotX
        choices_plotX = [
            100,             # Fixed X for Goal, Off-target, Woodwork
            df['blockedX']   # blockedX for Blocked OR Saved
        ]
        df['plotX'] = np.select(conditions_plot_coords, choices_plotX, default=np.nan)

        # Choices for plotY
        choices_plotY = [
            df['goalMouthY'], # goalMouthY for Goal, Off-target, Woodwork
            df['blockedY']    # blockedY for Blocked OR Saved
        ]
        df['plotY'] = np.select(conditions_plot_coords, choices_plotY, default=np.nan)
        # --- END REVISED AGAIN ---

        # Drop rows where start or final plot coordinates are NaN (can't plot them)
        df.dropna(subset=['x', 'y', 'plotX', 'plotY'], inplace=True)

        return df
    except Exception as e:
        st.error(f"An error occurred during loading or processing the data: {e}")
        return pd.DataFrame()

df = load_and_process_data(PARQUET_FILE)

# --- Streamlit App Layout ---
st.set_page_config(layout="wide", page_title="Direct Free Kick Visualization")

st.title("🎯 Direct Free Kick Visualization")
st.markdown("Visualize direct free kicks by outcome category.")

if not df.empty:
    st.sidebar.header("Filter Options")

    # Select Box for Teams
    teams = sorted(df['Team'].unique().tolist())
    selected_team = st.sidebar.selectbox("Select Team:", ['All Teams'] + teams)

    # Select box for free kick outcome type
    unique_fk_types_in_data = sorted(df['fk_outcome_type'].unique().tolist())
    # Ensure a consistent order for the dropdown
    display_order = ['Goal', 'Saved', 'Blocked', 'Woodwork', 'Off-target', 'Unknown']
    fk_outcome_types_options = ['All'] + [t for t in display_order if t in unique_fk_types_in_data]

    selected_fk_outcome_type = st.sidebar.selectbox("Filter by Outcome Type:", options=fk_outcome_types_options)

    # Filter data based on selection
    filtered_df = df.copy()

    if selected_team != 'All Teams':
        filtered_df = filtered_df[filtered_df['Team'] == selected_team]

    if selected_fk_outcome_type != 'All':
        filtered_df = filtered_df[filtered_df['fk_outcome_type'] == selected_fk_outcome_type]

    st.sidebar.info(f"Displaying {len(filtered_df)} direct free kicks.")

    if not filtered_df.empty:
        # Define colors for the categories
        fk_colors = {
            'Goal': 'green',
            'Off-target': 'orange',
            'Woodwork': 'purple',
            'Saved': 'blue',
            'Blocked': 'red',
            'Unknown': 'gray'
        }

        fig, ax = plt.subplots(figsize=(12, 8))
        fig.patch.set_facecolor('#d9e2ee')
        ax.set_facecolor('#d9e2ee')

        draw_pitch(ax)

        # Plot free kicks, colored by fk_outcome_type
        # Iterate through the defined colors to ensure legend is correct and all types are plotted
        for fk_type, color in fk_colors.items():
            type_df = filtered_df[filtered_df['fk_outcome_type'] == fk_type]
            if not type_df.empty:
                for index, row in type_df.iterrows():
                    ax.plot([row['x'], row['plotX']], [row['y'], row['plotY']],
                            color=color, alpha=0.5, linewidth=1.5)
                    ax.arrow(row['x'], row['y'], row['plotX'] - row['x'], row['plotY'] - row['y'],
                             head_width=0.7, head_length=0.7, fc=color, ec=color, alpha=0.5,
                             length_includes_head=True)
                # Add a legend entry only if there are events for this type
                ax.plot([], [], color=color, linewidth=2, label=f'Outcome: {fk_type}')

        ax.legend(loc='upper right', bbox_to_anchor=(1.15, 1.05), facecolor='white', edgecolor='lightgrey')
        ax.set_title(f"Direct Free Kicks for {selected_team} (Total: {len(filtered_df)})", fontsize=16)

        st.pyplot(fig)

    else:
        st.warning(f"No direct free kicks found for the selected filters ({selected_team}, {selected_fk_outcome_type}).")
else:
    st.error("Data could not be loaded. Please check the file path and content, or if there are any Direct Freekicks in the data.")

st.markdown("""
<style>
.css-1d3z93x {
    padding-top: 2rem;
    padding-bottom: 10rem;
    padding-left: 5rem;
    padding-right: 5rem;
}
</style>
""", unsafe_allow_html=True)

