from __future__ import annotations

from backend.src.pipeline.asr import ASRSegment
from backend.src.pipeline.diarization import DiarizationSegment
from backend.src.pipeline.emotion import EmotionPrediction


def merge_results(
    asr_segments: list[ASRSegment],
    diarization_segments: list[DiarizationSegment],
    emotions: list[EmotionPrediction],
) -> list[dict[str, object]]:
    ordered_asr = sorted(asr_segments, key=lambda segment: segment.start)
    merged: list[dict[str, object]] = []

    for index, segment in enumerate(ordered_asr, start=1):
        speaker_id = _speaker_for_segment(segment, diarization_segments)
        emotion = emotions[index - 1] if index - 1 < len(emotions) else EmotionPrediction("neutral", 0.0)
        merged.append(
            {
                "segment_id": f"seg-{index:04d}",
                "start": segment.start,
                "end": segment.end,
                "speaker_id": speaker_id,
                "text": segment.text,
                "emotion": emotion.emotion,
                "confidence_asr": segment.confidence,
                "confidence_emotion": emotion.confidence,
                "language": segment.language,
            }
        )

    return merged


def _speaker_for_segment(segment: ASRSegment, diarization_segments: list[DiarizationSegment]) -> str:
    exact_matches = [
        diarization
        for diarization in diarization_segments
        if segment.start >= diarization.start and segment.end <= diarization.end
    ]
    if exact_matches:
        return exact_matches[0].speaker_id

    best_speaker_id = "SPEAKER_01"
    best_overlap = 0.0
    best_start = float("inf")
    for diarization in diarization_segments:
        overlap = min(segment.end, diarization.end) - max(segment.start, diarization.start)
        if overlap <= 0:
            continue
        if overlap > best_overlap or (overlap == best_overlap and diarization.start < best_start):
            best_overlap = overlap
            best_start = diarization.start
            best_speaker_id = diarization.speaker_id
    if best_overlap > 0:
        return best_speaker_id
    return "SPEAKER_01"
