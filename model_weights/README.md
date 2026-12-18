# AttendAI model files

The application loads these unmodified OpenCV Zoo binaries from this directory. The first locates faces. The second is used only for the opt-in volunteer demo.

| Model | Original source | License |
| --- | --- | --- |
| face_detection_yunet_2023mar.onnx | [OpenCV Zoo • YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | [MIT, Shiqi Yu](face_detection_yunet-LICENSE.txt) |
| face_recognition_sface_2021dec.onnx | [OpenCV Zoo • SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface) | [Apache 2.0](face_recognition_sface-LICENSE.txt) |

SFace contribution by Yaoyao Zhong, ONNX conversion credited to Chengrui Wang in the upstream documentation. The SHA-256 digests in SHA256SUMS for both models match their upstream Git LFS object IDs. Keep the license files with the binaries. No private references or face embeddings are bundled.

From the folder containing manage.py, run `python scripts/check_demo_assets.py` after installing requirements. On macOS you can also run `shasum -a 256 -c model_weights/SHA256SUMS` to check the files without Python dependencies.
