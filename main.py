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