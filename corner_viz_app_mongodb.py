import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.lines as lines
from pymongo import MongoClient  # ← ADD THIS
from pymongo.server_api import ServerApi  # ← ADD THIS
import urllib.parse  # ← ADD THIS

# --- Configuration ---
PARQUET_FILE = 'WS - BMD - Bundesliga 2024-25 - all games combined.parquet'

# --- Football Pitch Dimensions (Standardized for Understat/StatsBomb-like data) ---
PITCH_WIDTH = 68
PITCH_LENGTH = 105
DATA_MAX_X = 100
DATA_MAX_Y = 100 # Assuming y-coordinates max out at 100

# Function to draw a football pitch (re-used from cross_viz_app)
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


### --- Load Data ---
##@st.cache_data
##def load_and_process_data(file_path):
##    try:
##        df = pd.read_parquet(file_path)
##
##        # List of columns expected to be 0/1 integers
##        boolean_like_cols = ['CornerTaken', 'Chipped', 'Cross', 'RightFoot', 'LeftFoot',
##                             'ShotAssist', 'IntentionalAssist', 'BigChanceCreated',
##                             'IntentionalGoalAssist']
##
##        for col in boolean_like_cols:
##            if col in df.columns:
##                df[col] = df[col].astype(str).str.lower().replace({
##                    'true': '1', 'false': '0', '-': '0', '': '0'
##                })
##                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
##            else:
##                st.warning(f"Column '{col}' not found in the data. Adding with default 0.")
##                df[col] = 0
##
##        # Ensure 'outcomeType' is a string
##        if 'outcomeType' in df.columns:
##            df['outcomeType'] = df['outcomeType'].astype(str)
##        else:
##            st.warning("Column 'outcomeType' not found. Defaulting to 'Unknown'.")
##            df['outcomeType'] = 'Unknown'
##
##        # Ensure coordinates are numeric
##        for col in ['x', 'y', 'endX', 'endY']:
##            if col in df.columns:
##                df[col] = pd.to_numeric(df[col], errors='coerce')
##            else:
##                st.warning(f"Coordinate column '{col}' not found. Plots may be affected.")
##                df[col] = 0
##
##        # Drop rows where start/end coordinates are NaN (can't plot them)
##        df.dropna(subset=['x', 'y', 'endX', 'endY'], inplace=True)
##
##        # --- NEW: Create 'corner_type' column ---
##        # Initialize 'corner_type' for all rows
##        df['corner_type'] = 'long' # Default to long
##
##        # Condition for 'short' corners from top-of-pitch side (y > 99)
##        # Assuming y-coordinate 100 is the sideline for corner kicks
##        short_corner_from_top = (df['y'] > (DATA_MAX_Y - 1)) & (df['endY'] >= (DATA_MAX_Y - 10)) # endY within 10 units of top sideline
##
##        # Condition for 'short' corners from bottom-of-pitch side (y < 1)
##        # Assuming y-coordinate 0 is the sideline for corner kicks
##        short_corner_from_bottom = (df['y'] < 1) & (df['endY'] <= 10) # endY within 10 units of bottom sideline
##
##        # Apply conditions to set 'short'
##        df.loc[short_corner_from_top | short_corner_from_bottom, 'corner_type'] = 'short'
##        # --- END NEW ---
##
##        # Filter for only corners for this app
##        df = df[df['CornerTaken'] == 1].copy()
##
##        return df
##    except FileNotFoundError:
##        st.error(f"Error: The file '{file_path}' was not found. Please ensure it's in the same directory.")
##        return pd.DataFrame()
##    except Exception as e:
##        st.error(f"An error occurred while loading or processing the data: {e}")
##        return pd.DataFrame()
##
##df = load_and_process_data(PARQUET_FILE)


# --- NEW: Load from MongoDB ---
from pymongo import MongoClient
from pymongo.server_api import ServerApi
import urllib.parse

@st.cache_resource
def init_mongodb():
    """Initialize MongoDB connection"""
    username = st.secrets["mongodb"]["username"]
    password = st.secrets["mongodb"]["password"]
    cluster = st.secrets["mongodb"]["cluster"]
    
    encoded_password = urllib.parse.quote_plus(password)
    connection_string = f"mongodb+srv://{username}:{encoded_password}@{cluster}/?retryWrites=true&w=majority"
    
    client = MongoClient(connection_string, server_api=ServerApi('1'))
    return client[st.secrets["mongodb"]["database_name"]]

@st.cache_data(ttl=600)
def load_data_from_mongodb():
    """Load and process data from MongoDB"""
    db = init_mongodb()
    collection = db["corners"]
    
    # Load all corner kicks
    cursor = collection.find({})
    df = pd.DataFrame(list(cursor))
    
    # Drop MongoDB's _id column
    if '_id' in df.columns:
        df = df.drop('_id', axis=1)
    
    # --- YOUR EXISTING PROCESSING LOGIC (unchanged) ---
    # List of columns expected to be 0/1 integers
    boolean_like_cols = ['CornerTaken', 'Chipped', 'Cross', 'RightFoot', 'LeftFoot',
                         'ShotAssist', 'IntentionalAssist', 'BigChanceCreated',
                         'IntentionalGoalAssist']

    for col in boolean_like_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.lower().replace({
                'true': '1', 'false': '0', '-': '0', '': '0'
            })
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
        else:
            st.warning(f"Column '{col}' not found in the data. Adding with default 0.")
            df[col] = 0

    # Ensure 'outcomeType' is a string
    if 'outcomeType' in df.columns:
        df['outcomeType'] = df['outcomeType'].astype(str)
    else:
        st.warning("Column 'outcomeType' not found. Defaulting to 'Unknown'.")
        df['outcomeType'] = 'Unknown'

    # Ensure coordinates are numeric
    for col in ['x', 'y', 'endX', 'endY']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        else:
            st.warning(f"Coordinate column '{col}' not found. Plots may be affected.")
            df[col] = 0

    # Drop rows where start/end coordinates are NaN (can't plot them)
    df.dropna(subset=['x', 'y', 'endX', 'endY'], inplace=True)

    # Create 'corner_type' column
    DATA_MAX_Y = 100
    df['corner_type'] = 'long'
    short_corner_from_top = (df['y'] > (DATA_MAX_Y - 1)) & (df['endY'] >= (DATA_MAX_Y - 10))
    short_corner_from_bottom = (df['y'] < 1) & (df['endY'] <= 10)
    df.loc[short_corner_from_top | short_corner_from_bottom, 'corner_type'] = 'short'

    # Filter for only corners (already are, but just to be safe)
    df = df[df['CornerTaken'] == 1].copy()

    return df

# Load the data
df = load_data_from_mongodb()
# --- END NEW CODE ---



# --- Streamlit App Layout ---
st.set_page_config(layout="wide", page_title="Football Corner Visualization")

st.title("🥅 Bundesliga 2024-25 corners")
st.markdown("Visualise corners and filter by type & characteristics.")
st.markdown("The initial load may take a few seconds.")

if not df.empty:
    st.sidebar.header("Filter options")

    # Select Box for Teams
    teams = sorted(df['Team'].unique().tolist())
    selected_team = st.sidebar.selectbox("Select team:", ['All teams'] + teams)

    # Select box for corner type (short/long)
    corner_types = ['All', 'short', 'long']
    selected_corner_type = st.sidebar.selectbox("Select corner type:", options=corner_types)

    # Multiselect for specific corner types (0/1 columns)
    available_corner_attributes = [col for col in ['Chipped', 'Cross', 'RightFoot', 'LeftFoot',
                                                  'ShotAssist', 'IntentionalAssist', 'BigChanceCreated',
                                                  'IntentionalGoalAssist'] # CornerTaken is already filtered
                                   if col in df.columns]

    selected_corner_attributes = st.sidebar.multiselect(
        "Filter by corner attribute (select one or more):",
        options=available_corner_attributes,
        help="Select attributes that the corner must possess."
    )

    # Filter data based on selection
    filtered_df = df.copy() # Start with all processed corners

    if selected_team != 'All teams':
        filtered_df = filtered_df[filtered_df['Team'] == selected_team]

    if selected_corner_type != 'All':
        filtered_df = filtered_df[filtered_df['corner_type'] == selected_corner_type]

    # Apply filters for selected corner attributes
    for col_attr in selected_corner_attributes:
        filtered_df = filtered_df[filtered_df[col_attr] == 1]

    st.sidebar.info(f"Displaying {len(filtered_df)} corners.")

    if not filtered_df.empty:
        # Determine colors for outcomeType
        outcome_colors = {
            'Successful': 'green',
            'Unsuccessful': 'red',
            'Unknown': 'gray'
        }

        fig, ax = plt.subplots(figsize=(12, 8))
        fig.patch.set_facecolor('#d9e2ee')
        ax.set_facecolor('#d9e2ee')

        draw_pitch(ax)

        # Plot corners, colored by outcomeType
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
                ax.plot([], [], color=outcome_colors[outcome], linewidth=2, label=f'Outcome: {outcome}')

        ax.legend(loc='upper right', bbox_to_anchor=(1.15, 1.05), facecolor='white', edgecolor='lightgrey')
        ax.set_title(f"Corners for {selected_team} (Total: {len(filtered_df)})", fontsize=16)

        st.pyplot(fig)

    else:
        st.warning(f"No corners found for the selected filters ({selected_team}, {selected_corner_type}, {selected_corner_attributes}).")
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
