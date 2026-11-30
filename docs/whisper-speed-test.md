# Whisper speed test (2026-11-18)

Issue #4. Purpose: choose the Whisper model size for EduCut on the development laptop.

- Clip: a 2 min 55 s recorded student presentation (my own, single speaker, laptop microphone, already edited)
- Machine: Windows 11, Intel i5-13420H, 16 GB RAM, NVIDIA RTX 3050 Laptop GPU (6 GB), Python 3.14.6
- Library: faster-whisper 1.2.1 (CTranslate2 4.9.0), English, default settings
- Script: `backend/scripts/whisper_speed_test.py`. Models were already downloaded, so load times do not include downloads.

| Model | Device | Compute type | Clip length (s) | Load (s) | Transcribe (s) | Real-time factor | Segments |
| --- | --- | --- | --- | --- | --- | --- | --- |
| small | cuda | float16 | 175.1 | 5.5 | 6.3 | 0.036 | 26 |
| small | cpu | int8 | 175.1 | 1.9 | 27.2 | 0.156 | 27 |
| medium | cuda | float16 | 175.1 | 5.6 | 13.0 | 0.074 | 27 |
| medium | cpu | int8 | 175.1 | 5.9 | 91.0 | 0.520 | 25 |

Real-time factor (RTF) = transcription time / clip length. Lower is faster.

## Decision

- **Use `medium` on the GPU (float16) as the default.** Its RTF of 0.074 is well under the 0.2 target, so a 5-minute video takes about 22 seconds to transcribe. It is the larger and more accurate of the two models.
- **Fallback: `small` on the CPU (int8)** for machines without an NVIDIA GPU. RTF 0.156, so about 47 seconds for a 5-minute video. `medium` on the CPU (RTF 0.52, about 2.5 minutes) is too slow for the usability study.

## Limitations

- One clip, one run per setting. Times can vary between runs.
- The clip was already edited, so it has fewer pauses and filler words than a raw recording. This affects accuracy more than speed.
- Speed only. Caption accuracy (word error rate) is measured in issue #13 against reference transcripts.
