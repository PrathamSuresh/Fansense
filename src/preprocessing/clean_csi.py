import numpy as np

nan_count = 0
inf_count = 0
constant_packets = 0
total_packets = 0

for recording in recordings:

    amplitude, phase = decode_recording(recording["data"])

    total_packets += amplitude.shape[0]

    nan_count += np.isnan(amplitude).sum()
    inf_count += np.isinf(amplitude).sum()

    constant_packets += np.sum(
        np.std(amplitude, axis=1) == 0
    )

print("Total packets:", total_packets)
print("NaN values:", nan_count)
print("Infinite values:", inf_count)
print("Constant amplitude packets:", constant_packets)