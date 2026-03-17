import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.lines as lines

# --- Configuration ---
PARQUET_FILE = 'WS - BMD - Bundesliga 2024-25 - all games combined.parquet'

# --- Football Pitch Dimensions (Standardized for Understat/StatsBomb-like data) ---
PITCH_WIDTH = 68
PITCH_LENGTH = 105
DATA_MAX_X = 100
DATA_MAX_Y = 100

# Function to draw a football pitch (no changes here from previous version)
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

# --- Load Data ---
@st.cache_data
def load_data(file_path):
    try:
        df = pd.read_parquet(file_path)

        # List of columns expected to be 0/1 integers
        boolean_like_cols = ['Cross', 'FreeKickPass', 'CornerTaken', 'DirectFK', 'Chipped',
                             'RightFoot', 'LeftFoot', 'ShotAssist', 'IntentionalAssist',
                             'BigChanceCreated', 'IntentionalGoalAssist', 'BlockedCross']

        for col in boolean_like_cols:
            if col in df.columns:
                # Ensure it's treated as string first, then convert to 0/1 int
                df[col] = df[col].astype(str).str.lower().replace({
                    'true': '1', 'false': '0', '-': '0', '': '0' # Added '' for potential empty strings
                })
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            else:
                st.warning(f"Column '{col}' not found in the data.")
                df[col] = 0 # Add column with default 0 if missing to avoid errors later

        # Ensure 'outcomeType' is a string
        if 'outcomeType' in df.columns:
            df['outcomeType'] = df['outcomeType'].astype(str)
        else:
            st.warning("Column 'outcomeType' not found in the data. Defaulting to 'Unknown'.")
            df['outcomeType'] = 'Unknown' # Add column with default if missing

        # Ensure coordinates are numeric
        for col in ['x', 'y', 'endX', 'endY']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            else:
                st.warning(f"Coordinate column '{col}' not found. Some plots may be affected.")
                df[col] = 0 # Default to 0 if coordinate column missing

        # Drop rows where start/end coordinates are NaN (can't plot them)
        df.dropna(subset=['x', 'y', 'endX', 'endY'], inplace=True)

        return df
    except FileNotFoundError:
        st.error(f"Error: The file '{file_path}' was not found. Please ensure it's in the same directory.")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"An error occurred while loading or processing the data: {e}")
        return pd.DataFrame()

df = load_data(PARQUET_FILE)

# --- Streamlit App Layout ---
st.set_page_config(layout="wide", page_title="Football Cross Visualization")

st.title("⚽ Football Cross Visualization")
st.markdown("Visualize crosses and filter by their characteristics.")

if not df.empty:
    st.sidebar.header("Filter Options")

    # Select Box for Teams
    teams = sorted(df['Team'].unique().tolist())
    selected_team = st.sidebar.selectbox("Select Team:", ['All Teams'] + teams)

    # Multiselect for specific cross types (0/1 columns)
    # Filter for columns that actually exist in the DataFrame
    available_cross_types = [col for col in ['FreeKickPass', 'CornerTaken', 'DirectFK', 'Chipped',
                                             'RightFoot', 'LeftFoot', 'ShotAssist', 'IntentionalAssist',
                                             'BigChanceCreated', 'IntentionalGoalAssist', 'BlockedCross']
                             if col in df.columns]

    selected_cross_types = st.sidebar.multiselect(
        "Filter by Cross Type (select one or more):",
        options=available_cross_types,
        help="Select attributes that the cross must possess (e.g., FreeKickPass AND RightFoot)."
    )

    # Filter data based on selection
    filtered_df = df[df['Cross'] == 1].copy()

    if selected_team != 'All Teams':
        filtered_df = filtered_df[filtered_df['Team'] == selected_team]

    # Apply filters for selected cross types
    for col_type in selected_cross_types:
        filtered_df = filtered_df[filtered_df[col_type] == 1]

    st.sidebar.info(f"Displaying {len(filtered_df)} crosses.")

    if not filtered_df.empty:
        # Determine colors for outcomeType
        outcome_colors = {
            'Successful': 'green',
            'Unsuccessful': 'red',
            'Unknown': 'gray' # In case outcomeType is missing or other values appear
        }

        fig, ax = plt.subplots(figsize=(12, 8))
        fig.patch.set_facecolor('#d9e2ee')
        ax.set_facecolor('#d9e2ee')

        draw_pitch(ax)

        # Plot crosses, colored by outcomeType
        for outcome in outcome_colors.keys():
            outcome_df = filtered_df[filtered_df['outcomeType'] == outcome]
            if not outcome_df.empty:
                for index, row in outcome_df.iterrows():
                    color = outcome_colors[outcome]
                    ax.plot([row['x'], row['endX']], [row['y'], row['endY']],
                            color=color, alpha=0.4, linewidth=1)
                    ax.arrow(row['x'], row['y'], row['endX'] - row['x'], row['endY'] - row['y'],
                             head_width=0.7, head_length=0.7, fc=color, ec=color, alpha=0.4,
                             length_includes_head=True)
                # Add a legend entry for this outcome type
                ax.plot([], [], color=outcome_colors[outcome], linewidth=2, label=f'Outcome: {outcome}')

        ax.legend(loc='upper right', bbox_to_anchor=(1.15, 1.05), facecolor='white', edgecolor='lightgrey') # Positioning legend outside plot
        ax.set_title(f"Crosses for {selected_team} (Total: {len(filtered_df)})", fontsize=16)

        st.pyplot(fig)

    else:
        st.warning(f"No crosses found for the selected filters ({selected_team}, {selected_cross_types}).")
else:
    st.error("Data could not be loaded. Please check the file path and content.")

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

