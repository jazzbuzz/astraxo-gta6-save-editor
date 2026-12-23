# Networks inside ui/detect/models.bin that are not ours (2026-12-22)

Converted to the page's own int8 form by tools/detect/export_onnx.py (weights quantised per output channel, BatchNorm folded;
nothing else changed). The original files are not shipped.

| Network | Source (Hugging Face, pinned commit) | Licence | Used for |
| --- | --- | --- | --- |
| YuNet face_detection_yunet_2023mar | opencv/face_detection_yunet @ 3cc26e7f1014a5ee5d74a42acee58bafc9d0a310 (OpenCV Zoo; Copyright (c) 2020 Shiqi Yu) | MIT, LICENSE-YuNet-MIT.txt | finding faces and their 5 points |
| SFace face_recognition_sface_2021dec | opencv/face_recognition_sface @ 3d7082438a6e4551e840c9b2bb60b71e8da4b524 (OpenCV Zoo) | Apache-2.0, LICENSE-Apache-2.0.txt | the 128 face numbers |

YuNet may run on the graphics card through ui/detect/gpu.js (our own WebGPU code, the same int8 numbers).
Modified: yes (int8 quantisation and the conversion above), per Apache-2.0 section 4(b).
