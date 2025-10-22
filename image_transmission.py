import io, os, random, math
import numpy as np
import pandas as pd
from PIL import Image, ImageFile
from skimage.metrics import structural_similarity as ssim
import matplotlib.pyplot as plt

ImageFile.LOAD_TRUNCATED_IMAGES = True

# ---------------- CONFIG ----------------
PACKET_SIZE = 192
PACKET_LOSS = 0.05
TRIALS = 3

COLOR_MODES = ["RGB"]
COMP_METHODS = ["jpeg", "jpeg2000"]   # "jpeg2000"
COMP_RATES = [0.25, 0.5, 0.75]
TRUNC_STRATEGY = ["before", "after"]
CHUNK_SIZES = [16, 32, 64, 128, 256]
SAMPLE_IMAGE = "sample1.png"

SAVE_RECONSTRUCTED = True
OUT_DIR = "5pt_reconstructed"
CSV_OUT = "5pt_results_sweep.csv"

# LoRa PHY parameters
SF = 8
BW_HZ = 125_000
CR = 1
PREAMBLE = 8

def lora_time_on_air(pl_bytes, sf=SF, bw_hz=BW_HZ, cr=CR, preamble=PREAMBLE,
                     explicit_header=True, crc_on=True):
    H = 0 if explicit_header else 1
    CRC = 1 if crc_on else 0
    DE = 1 if (bw_hz == 125_000 and sf >= 11) else 0
    Tsym = (2**sf) / bw_hz
    Tpreamble = (preamble + 4.25) * Tsym
    term = (8*pl_bytes - 4*sf + 28 + 16*CRC - 20*H) / (4*(sf - 2*DE))
    Npayload = 8 + max(int(math.ceil(term)) * (cr + 4), 0)
    return Tpreamble + Npayload * Tsym

def compress_image(img, method, rate):
    buf = io.BytesIO()
    if method == "jpeg":
        jpeg_quality = int(5 + 90 * rate)
        img.save(buf, format="JPEG", quality=jpeg_quality)
    elif method == "jpeg2000":
        img.save(buf, format="JPEG2000", quality_mode='rates', quality_layers=[rate])
    return buf.getvalue()

def simulate_loss_indexed(data, loss_rate=PACKET_LOSS, pkt_size=PACKET_SIZE):
    packets = [data[i:i+pkt_size] for i in range(0, len(data), pkt_size)]
    kept = [(i, pkt) for i, pkt in enumerate(packets) if random.random() > loss_rate]
    return kept, len(packets)

def make_tile_grid(W, H, chunk_size):
    tiles=[]
    idx=0
    for y0 in range(0,H,chunk_size):
        for x0 in range(0,W,chunk_size):
            x1=min(x0+chunk_size,W)
            y1=min(y0+chunk_size,H)
            tiles.append((idx,(x0,y0,x1,y1)))
            idx+=1
    return tiles

def reassemble_indexed(mode, W,H,tiles,decoded_by_idx,fill=(0,0,0)):
    out=Image.new(mode,(W,H))
    for idx,(x0,y0,x1,y1) in tiles:
        if idx in decoded_by_idx:
            out.paste(decoded_by_idx[idx],(x0,y0))
        else:
            ph=Image.new(mode,(x1-x0,y1-y0),fill)
            out.paste(ph,(x0,y0))
    return out

def fidelity(ref, rec):
    ref_arr=np.array(ref)
    rec_arr=np.array(rec.resize(ref.size))
    euc=np.sqrt(np.mean((ref_arr.astype(float)-rec_arr.astype(float))**2))
    s=ssim(ref_arr,rec_arr,channel_axis=2 if ref_arr.ndim==3 else None,data_range=255)
    return s,euc

def run_trial(img_c,method,rate,trunc,chunk,T_PKT):
    rec_img=None; reconstructed=False
    try:
        if trunc=="before":
            W,H=img_c.size
            tiles=make_tile_grid(W,H,chunk)
            decoded_by_idx={}
            total_pkts=0; lost_pkts=0
            for idx,bbox in tiles:
                timg=img_c.crop(bbox)
                comp=compress_image(timg,method,rate)
                kept,n_total=simulate_loss_indexed(comp)
                total_pkts+=n_total
                lost_pkts+=(n_total-len(kept))

                if len(kept)==0:
                    continue
                joined=b"".join(pkt for _,pkt in kept)
                try:
                    dec=Image.open(io.BytesIO(joined))
                    dec.load()
                    if dec.mode!=img_c.mode: dec=dec.convert(img_c.mode)
                    if dec.size!=(bbox[2]-bbox[0],bbox[3]-bbox[1]):
                        dec=dec.resize((bbox[2]-bbox[0],bbox[3]-bbox[1]))
                    decoded_by_idx[idx]=dec
                except Exception:
                    # if tile corrupted, skip (will be black)
                    pass

            if decoded_by_idx:
                rec_img=reassemble_indexed(img_c.mode,W,H,tiles,decoded_by_idx,fill=(0,0,0))
                reconstructed=True
        else:
            comp=compress_image(img_c,method,rate)
            kept,n_total=simulate_loss_indexed(comp)
            total_pkts=n_total; lost_pkts=n_total-len(kept)
            kept_dict={i:p for i,p in kept}
            reconstructed_data=bytearray()
            for i in range(n_total):
                reconstructed_data.extend(kept_dict[i] if i in kept_dict else b'\x00'*PACKET_SIZE)
            try:
                rec_img=Image.open(io.BytesIO(reconstructed_data))
                reconstructed=True
            except: reconstructed=False

        time_down=total_pkts*T_PKT
        if reconstructed and rec_img:
            s,e=fidelity(img_c,rec_img)
        else:
            s,e=0,9999

        if SAVE_RECONSTRUCTED and reconstructed and rec_img:
            os.makedirs(OUT_DIR,exist_ok=True)
            fname=f"{method}_rate{rate}_chunk{chunk}_{random.randint(0,9999)}.jpg"
            rec_img.save(os.path.join(OUT_DIR,fname))

        return dict(rate=rate,trunc=trunc,chunk=chunk,packets=total_pkts,
                    lost=lost_pkts,time_s=time_down,ssim=s,err=e,reconstructed=reconstructed)
    except Exception as ex:
        print("Error:",ex)
        return dict(rate=rate,trunc=trunc,chunk=chunk,packets=0,lost=0,time_s=0,ssim=0,err=9999,reconstructed=False)

# ---------------- MAIN ----------------
if __name__=="__main__":
    img_ref=Image.open(SAMPLE_IMAGE)
    os.makedirs(OUT_DIR,exist_ok=True)
    T_PKT=lora_time_on_air(PACKET_SIZE,SF,BW_HZ,CR,PREAMBLE)
    results=[]
    print(f"[INFO] SF={SF}, BW={BW_HZ/1e3:.0f}kHz, Packet={PACKET_SIZE}B, ToA={T_PKT:.3f}s")

    for color in COLOR_MODES:
        img_c=img_ref.convert(color)
        for method in COMP_METHODS:
            for rate in COMP_RATES:
                for trunc in TRUNC_STRATEGY:
                    for chunk in CHUNK_SIZES:
                        trial_stats=[]
                        for _ in range(TRIALS):
                            trial_stats.append(run_trial(img_c,method,rate,trunc,chunk,T_PKT))
                        df_trial=pd.DataFrame(trial_stats)
                        res={
                            "mode":color,"method":method,"rate":rate,"trunc":trunc,"chunk":chunk,
                            "packets":df_trial["packets"].mean(),
                            "lost":df_trial["lost"].mean(),
                            "time_s":df_trial["time_s"].mean(),
                            "ssim":df_trial["ssim"].mean(),
                            "err":df_trial["err"].mean(),
                            "success_rate":df_trial["reconstructed"].mean()
                        }
                        results.append(res)
                        print(f"{method:8s} rate={rate:.2f} chunk={chunk:3d} "
                              f"→ time={res['time_s']:.1f}s  SSIM={res['ssim']:.3f}")

    df=pd.DataFrame(results)
    df.sort_values(by=["time_s"],ascending=True,inplace=True)
    df.to_csv(CSV_OUT,index=False)

    print("\n=== TOP CONFIGS ===")
    print(df.head(10).to_string(index=False))

    fig,ax=plt.subplots(1,2,figsize=(10,4))
    for m in df.method.unique():
        sub=df[df.method==m]
        ax[0].scatter(sub.time_s,sub.ssim,label=m)
        ax[1].scatter(sub.time_s,sub.err,label=m)

        # ax[0].set_xlim(0, 300)
        # ax[1].set_xlim(0, 300)
    ax[0].set_xlabel("Downlink time (s)"); ax[0].set_ylabel("Avg SSIM")
    ax[1].set_xlabel("Downlink time (s)"); ax[1].set_ylabel("Avg Euclidean Error")
    for a in ax: a.legend(); a.grid(True)
    plt.tight_layout(); plt.show()
