import cv2, os, glob
import numpy as np

files = sorted(glob.glob('Data Primer/jalan_tidak_rusak/*.jpg'))

candidates = []
for f in files:
    img = cv2.imread(f)
    if img is None: continue
    h, w = img.shape[:2]
    # Lower road ROI
    roi = img[int(0.60 * h):int(0.95 * h), int(0.15 * w):int(0.85 * w)]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    edges = cv2.Canny(gray, 30, 90)
    edge_density = np.sum(edges > 0) / edges.size
    std_dev = np.std(gray)
    med = np.median(gray)
    patch = (np.sum(gray < (med - 25)) + np.sum(gray > (med + 25))) / gray.size
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    
    # Combined score
    score = (edge_density * 100) * 1.5 + (std_dev / 5.0) + (patch * 20.0) + (min(lap_var, 500) / 50.0)
    candidates.append((score, os.path.basename(f), edge_density, std_dev, patch, lap_var))

candidates.sort(key=lambda x: x[0], reverse=True)

print(f"Total frame dianalisis: {len(candidates)}")
print("Daftar 40 Frame dengan Indikator Kerusakan Tertinggi di Video 4-12:")
header = f"{'Score':<8} {'Filename':<20} {'Edge':<8} {'StdDev':<8} {'Patch':<8} {'LapVar':<8}"
print(header)
print("-" * len(header))
for sc, fn, ed, st, pa, lp in candidates[:40]:
    print(f"{sc:<8.2f} {fn:<20} {ed:<8.4f} {st:<8.2f} {pa:<8.3f} {lp:<8.1f}")
