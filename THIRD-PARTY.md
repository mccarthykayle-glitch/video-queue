# Software and files made by other people

This repository's own code belongs to Kayle McCarthy. The jobs download the items below while they run. None of them is copied into this repository, and each keeps its own licence.

## Voice, fonts and tools

| Item | Licence | Used for |
|---|---|---|
| [Kokoro-82M voice model](https://huggingface.co/hexgrad/Kokoro-82M) | Apache-2.0 | The narrator's voice |
| [DM Sans](https://github.com/google/fonts/tree/main/ofl/dmsans) | SIL Open Font License 1.1 | Text in the videos |
| [DejaVu Sans Mono](https://dejavu-fonts.github.io/License.html) | DejaVu Fonts License | Commands in the videos |
| [FFmpeg](https://ffmpeg.org/legal.html) | LGPL or GPL, depending on the build | Making the video files |

## Python packages in requirements.txt

| Package | Licence |
|---|---|
| attrs | MIT |
| cffi | MIT-0 |
| cloudpickle | BSD-3-Clause |
| dlinfo | MIT |
| espeakng-loader | Not stated in the package. It carries eSpeak NG, which is GPL-3.0-or-later |
| flatbuffers | Apache-2.0 |
| joblib | BSD-3-Clause |
| kokoro-onnx | MIT |
| numpy | BSD-3-Clause, with parts under 0BSD, MIT and CC0-1.0 |
| onnxruntime | MIT |
| packaging | Apache-2.0 or BSD-2-Clause |
| phonemizer | GPL-3.0-or-later |
| pillow | MIT-CMU |
| protobuf | BSD-3-Clause |
| pycparser | BSD-3-Clause |
| soundfile | BSD-3-Clause |
| typing-extensions | PSF-2.0 |

**The GPL items** (phonemizer and eSpeak NG) only run on GitHub's computer to work out how words sound. Do not put them inside an app or a download that you hand out: the GPL could then require you to share that app's source code under the GPL too.

When you add a package to `requirements.txt`, add it here with its licence. `safety_check.py` fails until you do.
