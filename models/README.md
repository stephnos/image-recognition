# detect.tflite

The Pi code expects the SSD-style model from the class slides (class/score/count output tensors). Labels are in `coco_labels.txt` (car = line 3, index 2).

## Download

From the repo root on the Pi:

```bash
curl -L -o models/detect.tflite \
  https://github.com/google-coral/test_data/raw/master/ssdlite_mobilenet_v2_coco_quant_postprocess.tflite
```

## Or use your class file

Copy your assignment `detect.tflite` to `models/detect.tflite`.

## Check

```bash
ls -la models/detect.tflite
```
