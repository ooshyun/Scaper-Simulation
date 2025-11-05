"""
Scratch code for LUFS (Loudness Units Full Scale) calculation
Using pyloudnorm library - the standard for ITU-R BS.1770-4 loudness measurement
"""

import numpy as np
import soundfile as sf
import pyloudnorm as pyln

def calculate_lufs_scratch(audio_path):
    """
    Calculate LUFS for an audio file using pyloudnorm
    
    Args:
        audio_path: Path to audio file
    
    Returns:
        loudness in LUFS (float)
    """
    # Load audio file
    data, rate = sf.read(audio_path)
    
    # Create a loudness meter (ITU-R BS.1770-4)
    meter = pyln.Meter(rate)
    
    # Measure integrated loudness
    loudness = meter.integrated_loudness(data)
    
    return loudness


def normalize_audio_to_lufs(audio_data, sample_rate, target_lufs=-20.0):
    """
    Normalize audio to target LUFS level
    
    Args:
        audio_data: Audio data array
        sample_rate: Sample rate
        target_lufs: Target loudness in LUFS (default: -20.0)
    
    Returns:
        normalized_audio: Audio normalized to target LUFS
        current_lufs: Original LUFS value
    """
    # Create meter
    meter = pyln.Meter(sample_rate)
    
    # Measure current loudness
    current_lufs = meter.integrated_loudness(audio_data)
    
    # Normalize to target LUFS
    normalized_audio = pyln.normalize.loudness(audio_data, current_lufs, target_lufs)
    
    return normalized_audio, current_lufs


def process_audio_with_reference_db(foreground_path, background_path, 
                                     fg_ref_db=-20.0, bg_ref_db=-30.0,
                                     output_path='mixed_output.wav'):
    """
    Process foreground and background audio with reference dB levels (LUFS)
    This mimics what Scaper does internally
    
    Args:
        foreground_path: Path to foreground audio
        background_path: Path to background audio
        fg_ref_db: Reference dB (LUFS) for foreground
        bg_ref_db: Reference dB (LUFS) for background
        output_path: Path to save mixed output
    
    Returns:
        mixed_audio: Combined audio
        metadata: Dictionary with processing information
    """
    # Load audio files
    fg_data, fg_rate = sf.read(foreground_path)
    bg_data, bg_rate = sf.read(background_path)
    
    # Ensure same sample rate
    if fg_rate != bg_rate:
        raise ValueError(f"Sample rates must match: fg={fg_rate}, bg={bg_rate}")
    
    # Normalize foreground to reference dB
    fg_normalized, fg_original_lufs = normalize_audio_to_lufs(
        fg_data, fg_rate, fg_ref_db
    )
    
    # Normalize background to reference dB
    bg_normalized, bg_original_lufs = normalize_audio_to_lufs(
        bg_data, bg_rate, bg_ref_db
    )
    
    # Make them same length (use shorter length)
    min_length = min(len(fg_normalized), len(bg_normalized))
    fg_normalized = fg_normalized[:min_length]
    bg_normalized = bg_normalized[:min_length]
    
    # Mix the audio
    mixed_audio = fg_normalized + bg_normalized
    
    # Prevent clipping
    max_val = np.abs(mixed_audio).max()
    if max_val > 1.0:
        mixed_audio = mixed_audio / max_val * 0.99
    
    # Calculate final LUFS
    meter = pyln.Meter(fg_rate)
    final_lufs = meter.integrated_loudness(mixed_audio)
    
    # Save output
    sf.write(output_path, mixed_audio, fg_rate)
    
    metadata = {
        'foreground_original_lufs': fg_original_lufs,
        'background_original_lufs': bg_original_lufs,
        'foreground_target_lufs': fg_ref_db,
        'background_target_lufs': bg_ref_db,
        'final_mixed_lufs': final_lufs,
        'sample_rate': fg_rate
    }
    
    return mixed_audio, metadata


if __name__ == "__main__":
    # Example usage
    print("=== LUFS Calculation Scratch Code ===\n")
    
    # Example: Calculate LUFS for a file
    print("Library used: pyloudnorm")
    print("Standard: ITU-R BS.1770-4")
    print("\nThis is the industry-standard library for LUFS measurement")
    print("LUFS = Loudness Units relative to Full Scale")
    print("Common reference values:")
    print("  - Broadcast: -23 LUFS")
    print("  - Streaming (Spotify): -14 LUFS")
    print("  - Film: -20 to -27 LUFS")
    print("  - Background typically: -30 to -40 LUFS")
