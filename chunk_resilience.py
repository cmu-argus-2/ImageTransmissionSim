import io, os, random
import numpy as np
import pandas as pd
from PIL import Image, ImageFile
import matplotlib.pyplot as plt

ImageFile.LOAD_TRUNCATED_IMAGES = True

# ---------------- CONFIG ----------------
PACKET_SIZE = 192
TRIALS_PER_K = 10
CHUNK_SIZES = [16, 32, 64, 128, 256]
SAMPLE_IMAGE = "sample1.png"
METHOD = "jpeg"
RATE = 0.25  # heavy compression
# ----------------------------------------

def compress_image(img, method, rate):
    buf = io.BytesIO()
    if method == "jpeg":
        jpeg_quality = int(5 + 90 * rate)
        img.save(buf, format="JPEG", quality=jpeg_quality)
    elif method == "jpeg2000":
        img.save(buf, format="JPEG2000", quality_mode='rates', quality_layers=[rate])
    return buf.getvalue()

def packetize(data, pkt_size=PACKET_SIZE):
    return [data[i:i+pkt_size] for i in range(0, len(data), pkt_size)]

def try_decode(packets):
    joined = b"".join(packets)
    try:
        img = Image.open(io.BytesIO(joined))
        img.load()
        return True
    except Exception:
        return False

def chunk_resilience(tile_bytes, pkt_size=PACKET_SIZE, trials=TRIALS_PER_K):
    """Return failure probability vs number of lost packets."""
    packets = packetize(tile_bytes, pkt_size)
    n_total = len(packets)
    results = []
    for k_lost in range(0, n_total + 1):
        fail = 0
        for _ in range(trials):
            drop_idx = set(random.sample(range(n_total), k_lost)) if k_lost > 0 else set()
            kept = [p for i, p in enumerate(packets) if i not in drop_idx]
            if not try_decode(kept):
                fail += 1
        p_fail = fail / trials
        results.append((k_lost, p_fail))
    return n_total, results

def main():
    img_ref = Image.open(SAMPLE_IMAGE).convert("RGB")
    W, H = img_ref.size

    all_results = []

    plt.figure(figsize=(7,5))
    for chunk in CHUNK_SIZES:
        tile = img_ref.crop((0, 0, min(chunk, W), min(chunk, H)))
        comp = compress_image(tile, METHOD, RATE)
        n_total, curve = chunk_resilience(comp)
        df = pd.DataFrame(curve, columns=["lost_packets", "fail_prob"])
        df["chunk"] = chunk
        df["total_packets"] = n_total
        all_results.append(df)

        # Find 50% failure threshold
        k_crit = df.loc[df["fail_prob"] > 0.5, "lost_packets"].min()
        print(f"Chunk {chunk:3d}px → {n_total:2d} pkts, "
              f"critical lost packets (50% failure): {k_crit}")

        plt.plot(df["lost_packets"], df["fail_prob"],
                 marker="o", label=f"{chunk}px ({n_total} pkts)")

    plt.xlabel("Lost packets per chunk")
    plt.ylabel("Decode failure probability")
    plt.title(f"{METHOD.upper()} rate={RATE} (JPEG quality≈{int(5+90*RATE)})")
    plt.grid(True); plt.legend(title="Chunk size")
    plt.tight_layout(); plt.show()

    # Save all data
    df_all = pd.concat(all_results, ignore_index=True)
    df_all.to_csv("chunk_resilience_multi.csv", index=False)
    print("\nSaved results to chunk_resilience_multi.csv")

if __name__ == "__main__":
    main()
