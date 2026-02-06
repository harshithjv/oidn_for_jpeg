A simple python script to denoise a noisy image via Intel® Open Image Denoise executable as a POC. The script handles PFM conversions internally. The code is generated with help of Github copilot.

The denoise algorithm barely works for noisy real-world images as specified. It's best only for ray-traced images as documented. 

**TODO:** Using default settings. I will explore tweaking configuration in future.


# Setup Intel® Open Image Denoise executable files location in environment's PATH variable

```bat
set PATH=%PATH%;%CD%\oidn_bins\oidn-2.4.1.x64.windows\bin
```

*Note:* Installing binary within `oidn_bins` is optional. Should contain `oidnDenoise.exe` in the `bin` of extracted folder.
Refer [oidn_bins/Readme.md](./oidn_bins/Readme.md) file for download instruction.

# Execute

```
python denoise_jpeg.py <image.jpg>
```
