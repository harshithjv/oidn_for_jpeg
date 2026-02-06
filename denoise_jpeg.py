import subprocess
import numpy as np
from PIL import Image
import os
import sys
import struct

# CONFIG
OIDN_EXE = "oidnDenoise.exe"  # or full path

# PFM I/O functions
def save_pfm(filename, data):
    """Save float32 numpy array as PFM file (Portable Float Map)"""
    h, w = data.shape[:2]
    
    # Ensure data is float32 and in range [0, 1]
    data = np.clip(data.astype(np.float32), 0.0, 1.0)
    
    # Extract RGB channels
    if len(data.shape) == 3 and data.shape[2] >= 3:
        rgb = data[:, :, :3]
    elif len(data.shape) == 3:
        rgb = np.stack([data[:, :, 0]] * 3, axis=2)
    else:
        rgb = np.stack([data] * 3, axis=2)
    
    # PFM header (little-endian, 3 channels)
    with open(filename, 'wb') as f:
        f.write(b'PF\n')  # Magic number for color PFM
        f.write(f'{w} {h}\n'.encode())
        f.write(b'-1.0\n')  # Little-endian, scale factor
        
        # Write pixel data (BGR format for PFM)
        for y in range(h):
            for x in range(w):
                r, g, b = rgb[y, x, 0], rgb[y, x, 1], rgb[y, x, 2]
                f.write(struct.pack('<fff', b, g, r))  # BGR order

def load_pfm(filename):
    """Load PFM file as float32 numpy array"""
    with open(filename, 'rb') as f:
        # Read header
        magic = f.readline().decode().strip()
        if magic not in ('PF', 'Pf'):
            raise ValueError(f"Invalid PFM magic: {magic}")
        
        dims = f.readline().decode().strip().split()
        w, h = int(dims[0]), int(dims[1])
        
        scale = float(f.readline().decode().strip())
        
        # Read pixel data
        data = f.read(w * h * 3 * 4)
        
        # Parse as float32 (BGR order)
        pixels = np.frombuffer(data, dtype=np.float32).reshape(h, w, 3)
        
        # Convert BGR to RGB
        rgb = pixels[:, :, ::-1].copy()
        
        return rgb

# sRGB <-> Linear conversion
def srgb_to_linear(x):
    return np.where(
        x <= 0.04045,
        x / 12.92,
        ((x + 0.055) / 1.055) ** 2.4
    )

def linear_to_srgb(x):
    return np.where(
        x <= 0.0031308,
        x * 12.92,
        1.055 * (x ** (1 / 2.4)) - 0.055
    )

def denoise_jpeg(input_jpeg):
    """Denoise a JPEG image using PFM format"""
    
    # Generate output path
    base_name = os.path.splitext(input_jpeg)[0]
    output_jpeg = f"{base_name}.out.jpg"
    
    # Temp files (PFM format)
    temp_input_pfm = f"{base_name}_temp_input.pfm"
    temp_output_pfm = f"{base_name}_temp_output.pfm"
    
    try:
        # Load JPEG and normalize to [0, 1]
        print(f"Loading: {input_jpeg}")
        img = Image.open(input_jpeg).convert("RGB")
        img_np = np.asarray(img).astype(np.float32) / 255.0
        
        # Save as PFM (LDR format - already in sRGB)
        print(f"Saving temporary PFM: {temp_input_pfm}")
        save_pfm(temp_input_pfm, img_np)

        # Run OIDN on PFM (LDR mode for JPEG)
        print("Running OIDN denoiser...")
        cmd = [
            OIDN_EXE,
            "--ldr", temp_input_pfm,
            "--output", temp_output_pfm
        ]
        
        try:
            print(f"Executing command: {' '.join(cmd)}")
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            if result.stdout:
                print("OIDN stdout:", result.stdout)
            if result.stderr:
                print("OIDN stderr:", result.stderr)
        except subprocess.CalledProcessError as e:
            print(f"Error running OIDN (return code {e.returncode}):")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            raise

        # Load denoised PFM and convert to JPEG
        print(f"Loading denoised PFM: {temp_output_pfm}")
        denoised_np = load_pfm(temp_output_pfm)
        
        # Clip to valid range and convert to uint8
        denoised_np = np.clip(denoised_np, 0.0, 1.0)
        denoised_uint8 = (denoised_np * 255.0).astype(np.uint8)
        
        # Save as JPEG with high quality
        output_img = Image.fromarray(denoised_uint8, mode="RGB")
        output_img.save(output_jpeg, quality=95, subsampling=0)
        print(f"Done: {output_jpeg}")
        
        return output_jpeg
        
    finally:
        # Clean up temp files
        if os.path.exists(temp_input_pfm):
            os.remove(temp_input_pfm)
        if os.path.exists(temp_output_pfm):
            os.remove(temp_output_pfm)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python denoise_jpeg.py <input_jpg_path>")
        print("Example: python denoise_jpeg.py input.jpg")
        sys.exit(1)
    
    input_file = sys.argv[1]
    
    if not os.path.exists(input_file):
        print(f"Error: File not found: {input_file}")
        sys.exit(1)
    
    denoise_jpeg(input_file)
