import streamlit as st
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import os
import matplotlib.image as mpimg

# --- Configuration ---
PARQUET_FILE = r'C:\Users\warre\AppData\Local\Programs\Python\Python313\WS - BMD - Bundesliga 2024-25 - all games combined.parquet'
PITCH_IMAGE_PATH = r'C:\Users\warre\Videos\club badges\Pitch WP1 NO LOGO by pen box horizontal v1.png'
MINIMUM_PASSES = 30 # New: Minimum number of passes required for a player to be selectable

# --- Football Pitch Dimensions (Standardized for 0-100 data) ---
DATA_MAX_X = 100
DATA_MAX_Y = 100

def rgb2gray(rgb):
    return np.dot(rgb[...,:3], [0.2989, 0.5870, 0.1140])

def draw_custom_pitch(ax, image_path):
    if not os.path.exists(image_path):
        st.error(f"Error: Custom pitch image '{image_path}' not found. Please check the path.")
        draw_default_pitch(ax)
        return
    try:
        img = mpimg.imread(image_path)
        gray = rgb2gray(img)
        ax.imshow(gray, cmap=plt.get_cmap('gray'), vmin=0, vmax=1,
                  extent=[0, DATA_MAX_X, 0, DATA_MAX_Y])
        ax.axis('off')
        ax.set_xlim(0, DATA_MAX_X)
        ax.set_ylim(0, DATA_MAX_Y)
        ax.set_aspect('equal', adjustable='box')
    except Exception as e:
        st.error(f"Error loading custom pitch image: {e}. Falling back to default pitch.")
        draw_default_pitch(ax)

def draw_default_pitch(ax, pitch_length=DATA_MAX_X, pitch_width=DATA_MAX_Y, line_color='grey', line_width=1.5):
    half_pitch_length = pitch_length / 2
    half_pitch_width = pitch_width / 2
    ax.plot([0, pitch_length], [0, 0], color=line_color, linewidth=line_width)
    ax.plot([0, pitch_length], [pitch_width, pitch_width], color=line_color, linewidth=line_width)
    ax.plot([0, 0], [0, pitch_width], color=line_color, linewidth=line_width)
    ax.plot([pitch_length, pitch_length], [0, pitch_width], color=line_color, linewidth=line_width)
    ax.plot([half_pitch_length, half_pitch_length], [0, pitch_width], color=line_color, linewidth=line_width)
    center_circle = patches.Circle((half_pitch_length, half_pitch_width), 9.15, edgecolor=line_color, facecolor='None', linewidth=line_width)
    ax.add_patch(center_circle)
    ax.add_patch(patches.Rectangle((0, (pitch_width/2) - (100 * 5.5/68)/2), (100 * 5.5/105), (100 * 5.5/68), edgecolor=line_color, facecolor='None', linewidth=line_width))
    ax.add_patch(patches.Rectangle((pitch_length - (100 * 5.5/105), (pitch_width/2) - (100 * 5.5/68)/2), (100 * 5.5/105), (100 * 5.5/68), edgecolor=line_color, facecolor='None', linewidth=line_width))
    ax.add_patch(patches.Rectangle((0, (pitch_width/2) - (100 * 16.5/68)/2), (100 * 16.5/105), (100 * 16.5/68), edgecolor=line_color, facecolor='None', linewidth=line_width))
    ax.add_patch(patches.Rectangle((pitch_length - (100 * 16.5/105), (pitch_width/2) - (100 * 16.5/68)/2), (100 * 16.5/105), (100 * 16.5/68), edgecolor=line_color, facecolor='None', linewidth=line_width))
    ax.plot((100 * 11/105), pitch_width / 2, 'o', color=line_color, markersize=3)
    ax.plot(pitch_length - (100 * 11/105), pitch_width / 2, 'o', color=line_color, markersize=3)
    ax.set_xlim(0, pitch_length)
    ax.set_ylim(0, pitch_width)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off')

@st.cache_data
def load_data(file_path):
    if not os.path.exists(file_path):
        st.error(f"Error: The file '{file_path}' was not found. Please ensure it's in the correct directory.")
        return pd.DataFrame()
    try:
        df = pd.read_parquet(file_path)
        if 'type' in df.columns:
            df['type'] = df['type'].astype(str)
        else:
            st.warning("Column 'type' not found. Cannot filter for passes.")
            return pd.DataFrame()
        coord_cols = ['x', 'y', 'endX', 'endY']
        for col in coord_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            else:
                st.warning(f"Coordinate column '{col}' not found. Clustering may be affected.")
                df[col] = np.nan
        if 'Team' not in df.columns:
            st.warning("Column 'Team' not found. Team filtering will not be available.")
            df['Team'] = 'Unknown Team'
        if 'Player' not in df.columns:
            st.warning("Column 'Player' not found. Player filtering will not be available.")
            df['Player'] = 'Unknown Player'
        return df
    except Exception as e:
        st.error(f"An error occurred while loading or processing the data: {e}")
        return pd.DataFrame()

# --- Streamlit App Layout ---
st.set_page_config(layout="wide", page_title="Pass Type Clustering")
st.title("⚽ Pass Type Clustering by Trajectory")
st.markdown(f"Discover a player's most frequent pass types using K-Means clustering. Players shown must have at least {MINIMUM_PASSES} passes.")

df_full = load_data(PARQUET_FILE)

if not df_full.empty:
    st.sidebar.header("Filter Options")
    df_passes = df_full[df_full['type'] == 'Pass'].copy()

    if df_passes.empty:
        st.warning("No 'Pass' events found in the data after initial filtering.")
        st.stop()
    
    df_passes.dropna(subset=['x', 'y', 'endX', 'endY'], inplace=True)
    
    if df_passes.empty:
        st.warning("No complete pass data (start/end coordinates) found in the dataset after initial filtering.")
        st.stop()

    teams = sorted(df_passes['Team'].unique().tolist())
    selected_team = st.sidebar.selectbox("Select Team:", ['All Teams'] + teams)

    if selected_team != 'All Teams':
        df_passes = df_passes[df_passes['Team'] == selected_team].copy()

    player_pass_counts = df_passes['Player'].value_counts()
    eligible_players_df = player_pass_counts[player_pass_counts >= MINIMUM_PASSES].index.tolist()
    
    players = sorted(eligible_players_df)
    
    if not players:
        st.warning(f"No players found with at least {MINIMUM_PASSES} passes for {selected_team}.")
        st.stop()

    selected_player = st.sidebar.selectbox("Select Player:", ['Select a Player'] + players)

    if selected_player == 'Select a Player':
        st.info("Please select a player from the sidebar to visualize their pass types.")
        st.stop()

    player_passes = df_passes[df_passes['Player'] == selected_player].copy()
    player_passes.dropna(subset=['x', 'y', 'endX', 'endY'], inplace=True) 

    if player_passes.empty:
        st.warning(f"No complete pass data (start/end coordinates) found for {selected_player} within the selected team, "
                   "or passes fell below the minimum threshold after further filtering.")
        st.stop()

    st.sidebar.info(f"Analyzing {len(player_passes)} passes for {selected_player} ({selected_team}).")

    max_k = min(len(player_passes), 4)

    if max_k >= 2:
        n_clusters = st.sidebar.slider(
            "Number of Pass Types (k-clusters):",
            min_value=2,
            max_value=max_k,
            value=min(4, max_k),
            help="Choose 'n' to find the 'n' most common pass types. Higher values mean more granular types."
        )

        X = player_passes[['x', 'y', 'endX', 'endY']]
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        player_passes['cluster'] = kmeans.fit_predict(X_scaled)

        cluster_centers_scaled = kmeans.cluster_centers_
        cluster_centers = scaler.inverse_transform(cluster_centers_scaled)
        cluster_center_df = pd.DataFrame(cluster_centers, columns=['avg_x', 'avg_y', 'avg_endX', 'avg_endY'])

        cluster_counts_full = player_passes['cluster'].value_counts()
        top_clusters_indices = cluster_counts_full.index.tolist()[:n_clusters]

        st.subheader(f"Top {n_clusters} Pass Types for {selected_player} ({selected_team})")

        n_rows = (n_clusters + 1) // 2 if n_clusters > 2 else 1
        n_cols = 2 if n_clusters > 1 else 1
        
        fig, axes = plt.subplots(n_rows, n_cols, figsize=(16, 8 * n_rows))
        axes = axes.flatten()

        colors = plt.cm.get_cmap('tab10', n_clusters)

        for idx, cluster_id in enumerate(top_clusters_indices):
            ax = axes[idx]
            fig.patch.set_facecolor('#d9e2ee')
            ax.set_facecolor('#d9e2ee')

            draw_custom_pitch(ax, PITCH_IMAGE_PATH)

            current_cluster_passes = player_passes[player_passes['cluster'] == cluster_id]
            
            # --- RE-INSERTED: Plot all individual passes in the cluster (lighter lines) ---
            for _, row in current_cluster_passes.iterrows():
                ax.plot([row['x'], row['endX']], [row['y'], row['endY']],
                        color=colors(cluster_id % 10),
                        alpha=0.2,
                        linewidth=1.0,
                        zorder=1) # Plot below the centroid
            # --- END RE-INSERTED ---

            avg_x = cluster_center_df.loc[cluster_id, 'avg_x']
            avg_y = cluster_center_df.loc[cluster_id, 'avg_y']
            avg_endX = cluster_center_df.loc[cluster_id, 'avg_endX']
            avg_endY = cluster_center_df.loc[cluster_id, 'avg_endY']
            count = cluster_counts_full.get(cluster_id, 0)

            color = colors(cluster_id % 10)

            ax.arrow(avg_x, avg_y, avg_endX - avg_x, avg_endY - avg_y,
                     head_width=1.5, head_length=1.5, fc=color, ec=color,
                     linewidth=4, alpha=1.0, zorder=3)

            ax.plot(avg_x, avg_y, 'o', color='white', markersize=8, markeredgecolor='black', zorder=4)

            ax.set_title(f'Pass Type {cluster_id+1} (Count: {count})', fontsize=14, pad=10)

        for i in range(len(top_clusters_indices), len(axes)):
            fig.delaxes(axes[i])

        plt.tight_layout(rect=[0, 0, 0.9, 1])
        fig.suptitle(f"Clustered Pass Types for {selected_player} ({selected_team})", fontsize=20, y=1.02)
        st.pyplot(fig)

        st.markdown("---")
        st.subheader("Cluster Details")
        full_cluster_info = cluster_center_df.copy()
        full_cluster_info['Count'] = cluster_counts_full
        full_cluster_info.index.name = 'Pass Type (Cluster ID)'
        st.dataframe(full_cluster_info.round(2))
        st.write("Each row represents the average (centroid) start and end coordinates for a discovered pass type. 'Count' indicates how many passes fall into that type.")
    else:
        st.warning(f"Not enough passes ({len(player_passes)}) for {selected_player} to perform clustering with at least 2 types. Please select a player with more passes, or adjust the minimum pass threshold.")
        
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


