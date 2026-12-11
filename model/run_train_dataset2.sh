#!/bin/bash
# Trening dataset2 (VGA + zoom) na Apple Metal GPU
set -euo pipefail
cd "$(dirname "$0")"
export TF_CPP_MIN_LOG_LEVEL=1
echo "=== START $(date) PID=$$ ==="
venv_dataset2/bin/python - <<'PY'
import tensorflow as tf
gpus = tf.config.list_physical_devices("GPU")
print("Devices:", tf.config.list_physical_devices())
assert gpus, "Brak Metal GPU — pip install tensorflow-metal==1.1.0"
print("OK Metal:", gpus[0])
PY
exec venv_dataset2/bin/python -m axelerate.train -c config_dataset2.json
