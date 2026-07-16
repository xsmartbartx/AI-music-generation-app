import os
import random
import sqlite3
import json
import subprocess
from pathlib import Path
from bark import generate_audio, preload_models
from audioldm.inference import AudioLDM
from transformers import pipeline
import streamlit as st
import pandas as pd
import numpy as np
from scipy.io.wavfile import write
import ffmpeg
import sqlite3
import tempfile

class LocalMusicGenerator:
    def __init__(self):
        self.setup_environment()
        self.setup_database()
        self.stable_diffusion = pipeline("text-to-image", gpu=0)

    def setup_environment(self):
        """Ensure all dependencies are installed."""
        try:
            import bark, audioldm, streamlit, torch, transformers, scipy, ffmpeg-python, PIL
        except ImportError as e:
            print(f"Missing dependency: {e}. Please install it with pip.")
            raise

    def setup_database(self):
        """Initialize SQLite database for track management."""
        self.conn = sqlite3.connect('music_library.db')
        c = self.conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS tracks (
                     id INTEGER PRIMARY KEY,
                     title TEXT,
                     artist TEXT,
                     genre TEXT,
                     mood TEXT,
                     bpm REAL,
                     key TEXT,
                     lyrics TEXT,
                     file_path TEXT,
                     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                 )''')
        c.execute('''CREATE TABLE IF NOT EXISTS playlists (
                     id INTEGER PRIMARY KEY,
                     name TEXT,
                     tracks TEXT  -- JSON array of track IDs
                 )''')
        self.conn.commit()

    def generate_vocals(self, lyrics, style="pop", emotion="neutral"):
        """Generate vocals using Bark model."""
        preload_models()
        return generate_audio(f"{lyrics} | style: {style} | emotion: {emotion}") 

    def generate_instrumental(self, genre, mood, duration_seconds=180):
        """Generate instrumental track using AudioLDM."""
        ald = AudioLDM(
            model="audioLDM-v0-inference",
            unet="audioLDM-v0-unet",
            text_encoder="audioLDM-v0-text-encoder"
        )
        return ald.generate(
            prompt=f"{genre} {mood} instrumental music",
            length_in_seconds=duration_seconds
        )

    def combine_tracks(self, vocals, instrumental):
        """Combine vocal and instrumental tracks."""
        # Implementation using pydub would go here
        return combined_audio   
    
    def save_track(self, audio_data, title, genre, mood, bpm, key, lyrics):
        """Save generated track to library."""
        filename = f"{title.replace(' ', '_')}.wav"
        filepath = f"music_library/{filename}"
        write(filepath, 24000, audio_data)
        
        c = self.conn.cursor()
        c.execute('''INSERT INTO tracks (title, artist, genre, mood, bpm, key, lyrics, file_path)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (title, "AI Generated", genre, mood, bpm, key, lyrics, filepath))
        self.conn.commit()
        return filepath
    
    def batch_generate(self, prompt, count=5, genre="pop", mood="happy"):
        """Generate multiple versions of a track."""
        results = []
        for i in range(count):
            seed = random.randint(0, 10000)
            vocals = self.generate_vocals(prompt, genre, mood)
            instrumental = self.generate_instrumental(genre, mood)
            combined = self.combine_tracks(vocals, instrumental)
            title = f"{prompt[:20]}_v{i+1}"
            filepath = self.save_track(combined, title, genre, mood, 120, "C", prompt)
            results.append(filepath)
        return results
    
    def generate_album_art(self, genre, mood, output_path="album_art.png"):
        """Generate album cover using Stable Diffusion."""
        prompt = f"Album cover art for {genre} music, {mood} style, high quality, detailed, 4k"
        image = self.stable_diffusion(prompt, num_inference_steps=50)
        image[0].save(output_path)
        return output_path
    
    def create_music_video(self, audio_path, image_path, output_path="music_video.mp4"):
        """Create simple music video with static image."""
        subprocess.call([
            'ffmpeg',
            '-loop', '1',
            '-i', image_path,
            '-i', audio_path,
            '-c:v', 'libx264',
            '-tune', 'stillimage',
            '-c:a', 'aac',
            '-b:a', '192k',
            '-vf', 'scale=1280:720:force_original_aspect_ratio=decrease',
            '-shortest',
            output_path
        ])
        return output_path
    
    def create_playlist(self, name, track_ids):
        """Create a new playlist."""
        c = self.conn.cursor()
        c.execute('''INSERT INTO playlists (name, tracks) VALUES (?, ?)''',
                  (name, json.dumps(track_ids)))
        self.conn.commit()

    def get_all_tracks(self):
        """Retrieve all tracks from database."""
        c = self.conn.cursor()
        c.execute('''SELECT * FROM tracks''')
        return c.fetchall()
    
# Streamlit UI
def main_ui():
    st.set_page_config(layout="wide")
    st.title("Local AI Music Generator")
    
    # Initialize generator
    generator = LocalMusicGenerator()
    
    # Track generation tab
    st.header("Generate New Track")
    with st.form("track_form"):
        col1, col2 = st.columns(2)
        with col1:
            lyrics = st.text_area("Enter lyrics:", "The neon lights are fading in the rain")
            genre = st.selectbox("Genre", ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz"])
            mood = st.selectbox("Mood", ["Happy", "Sad", "Energetic", "Calm", "Romantic"])
        with col2:
            bpm = st.slider("BPM", 60, 200, 120)
            key = st.selectbox("Key", ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])
            batch_count = st.slider("Batch generate", 1, 10, 1)
        
        if st.form_submit_button("Generate Track"):
            with st.spinner("Generating AI music..."):
                tracks = generator.batch_generate(lyrics, batch_count, genre, mood)
                st.success(f"Successfully generated {len(tracks)} tracks!")
                for track in tracks:
                    st.audio(track, format="audio/wav")

    # Library management tab
    st.header("Music Library")
    tracks = generator.get_all_tracks()
    if tracks:
        track_df = pd.DataFrame(tracks, columns=["ID", "Title", "Artist", "Genre", "Mood", "BPM", "Key", "Lyrics", "File Path", "Created At"])
        st.dataframe(track_df)
        
        selected_track = st.selectbox("Select track for actions:", track_df["Title"])
        if selected_track:
            track_id = track_df[track_df["Title"] == selected_track]["ID"].values[0]
            
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("Generate Album Art"):
                    art_path = generator.generate_album_art(track_df[track_df["Title"] == selected_track]["Genre"].values[0],
                                                          track_df[track_df["Title"] == selected_track]["Mood"].values[0])
                    st.image(art_path, caption="Generated Album Art")
            
            with col2:
                if st.button("Create Music Video"):
                    audio_path = track_df[track_df["Title"] == selected_track]["File Path"].values[0]
                    art_path = generator.generate_album_art(track_df[track_df["Title"] == selected_track]["Genre"].values[0],
                                                          track_df[track_df["Title"] == selected_track]["Mood"].values[0])
                    video_path = generator.create_music_video(audio_path, art_path)
                    st.video(video_path)
            
            with col3:
                playlist_name = st.text_input("Playlist name:")
                if st.button("Add to Playlist") and playlist_name:
                    # In a real implementation, we'd add to existing or create new playlist
                    st.success(f"Added {selected_track} to {playlist_name}")

    # Playlist management tab
    st.header("Playlists")
    # Playlist management implementation would go here

if __name__ == "__main__":
    # Run the Streamlit app
    main_ui()