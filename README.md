# Image Transmission Simulation

## Grid Search

### Assumptions:
- 192 bytes per packet
- 125 kHz bandwidth
- 8 samples per symbol
- 8 bits per symbol
- 8 preamble bits
- 8 postamble bits
- 8 CRC bits
- 8 header bits

### Grid Search Parameters:
- Compression Method: JPEG, JPEG2000
- Compression Rate: 0.25, 0.5, 0.75
- Truncation Strategy: before or after compression
- Chunk Size: 16, 32, 64, 128, 256

### Objectives:
- Minimize the time to transmit the image
- Maximize the Structural Similarity Index (SSIM) of the reconstructed image
- Maximize the success rate of the reconstruction
- Minimize the Euclidean distance between the original and reconstructed image


## Results

### Overall Observations:
- Bigger Chunk Size results in less time to transmit the image (less compression overhead).
- But, bigger chunks are more vulnerable to packet loss and loosing the entire chunk.
- Compression of 25% is still able to achieve a good SSIM.
- JPEG2000 compression is not helping, and the image size is not reducing much.
- JPEG does not produce any image if truncation is done after compression (if any part of the header is lost).
- For JPEG, Truncation before compression is better than after compression.


### 10% Packet Loss

#### Top 10 configurations (based on time):
| Mode | Method | Rate | Trunc  | Chunk | Packets | Lost      | Time (s)  | SSIM     | Error     | Success Rate |
|------|--------|------|--------|-------|---------|-----------|-----------|----------|-----------|--------------|
| RGB  | jpeg   | 0.25 | before | 256   | 247.0   | 30.666667 | 134.178304| 0.158226 | 106.103401| 1.0          |
| RGB  | jpeg   | 0.25 | before | 128   | 301.0   | 30.666667 | 163.512832| 0.337974 | 98.419780 | 1.0          |
| RGB  | jpeg   | 0.50 | before | 256   | 361.0   | 38.000000 | 196.106752| 0.160274 | 98.577027 | 1.0          |
| RGB  | jpeg   | 0.50 | before | 128   | 413.0   | 45.000000 | 224.354816| 0.295609 | 99.656464 | 1.0          |
| RGB  | jpeg   | 0.75 | before | 256   | 503.0   | 51.333333 | 273.245696| 0.072395 | 118.459150| 1.0          |
| RGB  | jpeg   | 0.25 | before | 64    | 526.0   | 51.333333 | 285.740032| 0.525964 | 73.893419 | 1.0          |
| RGB  | jpeg   | 0.75 | before | 128   | 556.0   | 54.000000 | 302.036992| 0.311820 | 93.001800 | 1.0          |
| RGB  | jpeg   | 0.50 | before | 64    | 639.0   | 67.333333 | 347.125248| 0.472949 | 79.100722 | 1.0          |
| RGB  | jpeg   | 0.75 | before | 64    | 784.0   | 78.666667 | 425.893888| 0.509664 | 77.257540 | 1.0          |
| RGB  | jpeg   | 0.25 | before | 32    | 1379.0  | 136.333333| 749.116928| 0.561648 | 72.223465 | 1.0          |

#### Visually best looking:
25% Compression Rate, 64 chunk size, SSIM: 0.525964, Time: 285 seconds, Error: 73.893419, Size: 66 kB
| Original | Reconstructed|
|:---:|:---:|
| ![Original Image](sample1.png) | ![10% Packet Loss - Visually Best Looking](results/10pt_reconstructed/jpeg_rate0.25_chunk64_3964.jpg) |

#### Grid Search Plot:
![10% Packet Loss](results/10pt.png)

#### Grid Search Plot (only till 300s):
![10% Packet Loss (300s)](results/10pt_300less.png)

### 5% Packet Loss

#### Top 10 configurations (based on time):
| Mode | Method | Rate | Trunc  | Chunk | Packets | Lost      | Time (s)  | SSIM     | Error     | Success Rate |
|------|--------|------|--------|-------|---------|-----------|-----------|----------|-----------|--------------|
| RGB  | jpeg   | 0.25 | before | 256   | 247.0   | 10.666667 | 134.178304| 0.398180 | 76.861616 | 1.0          |
| RGB  | jpeg   | 0.25 | before | 128   | 301.0   | 15.333333 | 163.512832| 0.510975 | 71.942988 | 1.0          |
| RGB  | jpeg   | 0.50 | before | 256   | 361.0   | 19.666667 | 196.106752| 0.261624 | 98.464714 | 1.0          |
| RGB  | jpeg   | 0.50 | before | 128   | 413.0   | 23.000000 | 224.354816| 0.499543 | 70.321021 | 1.0          |
| RGB  | jpeg   | 0.75 | before | 256   | 503.0   | 31.000000 | 273.245696| 0.184566 | 100.592910| 1.0          |
| RGB  | jpeg   | 0.25 | before | 64    | 526.0   | 28.333333 | 285.740032| 0.649461 | 55.286192 | 1.0          |
| RGB  | jpeg   | 0.75 | before | 128   | 556.0   | 23.333333 | 302.036992| 0.455612 | 71.383162 | 1.0          |
| RGB  | jpeg   | 0.50 | before | 64    | 639.0   | 32.333333 | 347.125248| 0.677555 | 59.754098 | 1.0          |
| RGB  | jpeg   | 0.75 | before | 64    | 784.0   | 41.666667 | 425.893888| 0.679613 | 57.994755 | 1.0          |
| RGB  | jpeg   | 0.25 | before | 32    | 1379.0  | 71.666667 | 749.116928| 0.693093 | 50.004622 | 1.0          |

#### Visually best looking:
25% Compression Rate, 64 chunk size, SSIM: 0.649461, Time: 285 seconds, Error: 55.286192, Size: 70 kB
| Original | Reconstructed|
|:---:|:---:|
| ![Original Image](sample1.png) | ![5% Packet Loss - Visually Best Looking](results/5pt_reconstructed/jpeg_rate0.25_chunk64_1169.jpg) |

#### Grid Search Plot:
![5% Packet Loss](results/5pt.png)

#### Grid Search Plot (only till 300s):
![5% Packet Loss (300s)](results/5pt_300less.png)

## Chunk Resilience

This measures the probability of failure to decode a chunk based on the number of lost packets in that chunk.

![Chunk Resilience](results/chunk_resilience.png)