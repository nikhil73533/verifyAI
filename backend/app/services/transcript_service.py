"""
Transcript Service
Extracts timestamped transcripts from YouTube videos.
"""

import re
import logging
from typing import List, Dict, Any, Optional
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

logger = logging.getLogger(__name__)


class TranscriptService:
    def extract_video_id(self, url: str) -> Optional[str]:
        """Extract YouTube video ID from various URL formats."""
        patterns = [
            r"(?:v=|youtu\.be/|embed/|shorts/)([a-zA-Z0-9_-]{11})",
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def get_transcript(self, youtube_url: str) -> List[Dict[str, Any]]:
        """
        Fetch transcript with timestamps for a YouTube video.

        Returns:
            List of dicts: [{"text": "...", "start_time": 150.2}]

        Raises:
            ValueError: If video ID cannot be extracted or transcript unavailable.
        """
        video_id = self.extract_video_id(youtube_url)
        if not video_id:
            raise ValueError(f"Could not extract video ID from URL: {youtube_url}")

        try:
            # Try to get English transcript first, then fallback to any available
            api = YouTubeTranscriptApi()
            transcript_list = api.list(video_id)

            try:
                # transcript = transcript_list.find_transcript(["en", "en-US", "en-GB"])
                try:
                    transcript = transcript_list.find_manually_created_transcript([
                        "en", "hi", "ta", "te", "bn", "mr", "gu", "kn", "ml", "pa"
                    ])
                except:
                    transcript = transcript_list.find_generated_transcript([
                        "en", "hi", "ta", "te", "bn", "mr", "gu", "kn", "ml", "pa"
                    ])
            except NoTranscriptFound:
                # Fall back to first available and translate if needed
                transcript = transcript_list.find_generated_transcript(
                    [t.language_code for t in transcript_list]
                )
                if not transcript.is_translatable:
                    raise ValueError("No English transcript available and translation not possible.")
                transcript = transcript.translate("en")

            raw_entries = transcript.fetch()

            result = []
            for entry in raw_entries:
                text = entry.text.strip()
                if text:
                    result.append({
                        "text": text,
                        "start_time": round(entry.start, 2),
                    })

            if not result:
                raise ValueError("Transcript is empty.")

            logger.info(f"Extracted {len(result)} transcript segments for video {video_id}")
            return result

        except TranscriptsDisabled:
            raise ValueError("Transcripts are disabled for this video.")
        except NoTranscriptFound:
            raise ValueError("No transcript found for this video.")
        except Exception as e:
            logger.error(f"Transcript extraction failed for {video_id}: {e}")
            raise ValueError(f"Transcript extraction failed: {str(e)}")

    def get_full_text(self, transcript: List[Dict[str, Any]]) -> str:
        """Join all transcript segments into a single string."""
        return " ".join(seg["text"] for seg in transcript)
