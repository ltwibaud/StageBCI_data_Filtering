from scipy.signal import butter, lfilter_zi
import numpy as np

fs      = 250
lowcut  = 1.5
highcut = 20
order   = 6

b, a = butter(order//2, [lowcut/(fs/2), highcut/(fs/2)], btype='band')

# ── Calcul du zi ──────────────────────────────────────────────────────
zi = lfilter_zi(b, a)  # shape : (filter_order - 1,)

print("b_coeffs = {")
for v in b:
    print(f"    {v:.8f},")
print("}")

print("a_coeffs = {")
for v in a:
    print(f"    {v:.8f},")
print("}")

print("zi_coeffs = {")
for v in zi:
    print(f"    {v:.8f},")
print("}")