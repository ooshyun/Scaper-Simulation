"""
Scaper library implementation for background and foreground sound processing
Scaper uses reference dB (which relates to LUFS) for sound event placement
"""

import scaper
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
import os

def create_soundscape_with_scaper(foreground_path, background_path,
                                  fg_ref_db=-20.0, bg_ref_db=-30.0,
                                  duration=10.0,
                                  output_path='scaper_output.wav'):
    """
    Create a soundscape using Scaper with reference dB levels
    
    Scaper's ref_db parameter controls the loudness normalization
    internally similar to LUFS normalization
    
    Args:
        foreground_path: Path to foreground audio file
        background_path: Path to background audio file
        fg_ref_db: Reference dB for foreground events
        bg_ref_db: Reference dB for background
        duration: Duration of output in seconds
        output_path: Path to save output
    
    Returns:
        metadata: Scaper annotation and processing info
    """
    # Create a Scaper object
    sc = scaper.Scaper(
        duration=duration,
        fg_path=os.path.dirname(foreground_path),  # Directory containing foreground
        bg_path=os.path.dirname(background_path)   # Directory containing background
    )
    
    # Set sample rate
    sc.sr = 22050  # Can be changed based on your needs
    
    # Set reference dB for the scene
    # This is the reference level that Scaper uses for normalization
    sc.ref_db = bg_ref_db
    
    # Add background
    # label: list of allowed labels (folder names or 'const' for constant value)
    # source_file: list of allowed filenames or 'choose' for random
    # source_time: tuple (start_min, start_max) or 'const' for value
    sc.add_background(
        label=('const', os.path.basename(os.path.dirname(background_path))),
        source_file=('const', os.path.basename(background_path)),
        source_time=('const', 0)
    )
    
    # Add foreground event
    # Additional parameters:
    # - event_time: when the event starts
    # - event_duration: how long the event lasts
    # - snr: Signal-to-Noise Ratio (dB difference from background)
    # - pitch_shift: semitones to shift
    # - time_stretch: time stretching factor
    
    # Calculate SNR: foreground_ref_db - background_ref_db
    snr = fg_ref_db - bg_ref_db
    
    sc.add_event(
        label=('const', os.path.basename(os.path.dirname(foreground_path))),
        source_file=('const', os.path.basename(foreground_path)),
        source_time=('const', 0),
        event_time=('const', 0),
        event_duration=('const', duration),
        snr=('const', snr),  # This controls relative loudness
        pitch_shift=None,
        time_stretch=None
    )
    
    # Generate the audio and annotation
    audio, annotation, event_audio_list = sc.generate(
        audio_path=output_path,
        allow_repeated_label=True,
        allow_repeated_source=True,
        reverb=None,
        disable_sox_warnings=True,
        no_audio=False,
        txt_path=None
    )
    
    # Calculate LUFS of output
    meter = pyln.Meter(sc.sr)
    output_lufs = meter.integrated_loudness(audio)
    
    metadata = {
        'scaper_ref_db': sc.ref_db,
        'background_ref_db': bg_ref_db,
        'foreground_ref_db': fg_ref_db,
        'snr': snr,
        'output_lufs': output_lufs,
        'duration': duration,
        'sample_rate': sc.sr,
        'annotation': annotation
    }
    
    return audio, metadata


def scaper_simple_mix(foreground_path, background_path,
                      fg_snr_db=10.0,
                      output_path='scaper_simple_output.wav'):
    """
    Simplified Scaper mixing using SNR directly
    
    Args:
        foreground_path: Path to foreground audio
        background_path: Path to background audio
        fg_snr_db: SNR in dB (foreground louder than background by this amount)
        output_path: Output path
    
    Returns:
        audio, metadata
    """
    # Get directory paths
    fg_dir = os.path.dirname(foreground_path) or '.'
    bg_dir = os.path.dirname(background_path) or '.'
    
    # Create Scaper instance
    duration = 10.0
    sc = scaper.Scaper(duration=duration, fg_path=fg_dir, bg_path=bg_dir)
    sc.sr = 22050
    sc.ref_db = -20  # Reference dB for scene
    
    # Add background
    sc.add_background(
        label=('const', 'background'),
        source_file=('const', os.path.basename(background_path)),
        source_time=('const', 0)
    )
    
    # Add foreground with SNR
    sc.add_event(
        label=('const', 'foreground'),
        source_file=('const', os.path.basename(foreground_path)),
        source_time=('const', 0),
        event_time=('const', 0),
        event_duration=('const', duration),
        snr=('const', fg_snr_db),
        pitch_shift=None,
        time_stretch=None
    )
    
    # Generate
    audio, annotation, _ = sc.generate(
        audio_path=output_path,
        allow_repeated_label=True,
        allow_repeated_source=True,
        disable_sox_warnings=True
    )
    
    # Calculate LUFS
    meter = pyln.Meter(sc.sr)
    output_lufs = meter.integrated_loudness(audio)
    
    return audio, {'output_lufs': output_lufs, 'snr': fg_snr_db, 'ref_db': sc.ref_db}


def understand_scaper_ref_db():
    """
    Explanation of how Scaper uses ref_db
    """
    explanation = """
    === How Scaper Uses ref_db ===
    
    1. ref_db is the reference loudness level for the scene
       - Similar to target LUFS in loudness normalization
       - Typically set between -20 and -30 dB
    
    2. Background audio is normalized to ref_db
       - Background is adjusted to match this reference level
    
    3. Foreground events use SNR (Signal-to-Noise Ratio)
       - SNR = foreground_level - background_level
       - If ref_db = -30 and SNR = 10, foreground is at -20 dB
    
    4. Relationship to LUFS:
       - Scaper's dB scale corresponds to LUFS
       - ref_db = -20 means background normalized to -20 LUFS
       - SNR adjustments work the same as LUFS differences
    
    5. Workflow:
       a) Set ref_db (establishes the reference level)
       b) Background is normalized to ref_db
       c) Foreground SNR is relative to background
       d) Final mix depends on both ref_db and SNR values
    """
    return explanation


if __name__ == "__main__":
    print("=== Scaper Library Usage ===\n")
    print(understand_scaper_ref_db())
    print("\nKey Parameters:")
    print("- ref_db: Reference dB level (like target LUFS)")
    print("- snr: Signal-to-Noise Ratio for foreground vs background")
    print("- Scaper handles normalization internally using these values")
